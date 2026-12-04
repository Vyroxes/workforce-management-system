from datetime import date, datetime, time, timedelta
import random

from sqlalchemy import select

from app.database import database
from app.database.database import Base, get_session
from app.logic.auth import audit
from app.models import Absence, Department, Employee, Position, Task, TaskTimeEntry, User, WorkTimeEntry, ScheduleEntry
from app.security.passwords import hash_password
from app.utils.datetime_utils import to_utc, utcnow


DEMO_PASSWORD = 'adminadminadmin'


def seed_demo(reset=False):
    # Never reset the working database, even if this function is called directly.
    from pathlib import Path
    path = Path(database.engine.url.database)
    if path.parent.name != 'demo' or path.name != 'workforce.db':
        raise ValueError('Dane demonstracyjne wymagają bazy demo/workforce.db.')
    if reset:
        Base.metadata.drop_all(database.engine)
        Base.metadata.create_all(database.engine)
        (path.parent / 'remembered-session.bin').unlink(missing_ok=True)
    with get_session(write=True) as session:
        if session.scalar(select(User.id).limit(1)):
            return False
        rng = random.Random(42)
        now = utcnow()
        today = date.today()
        month = today.replace(day=1)
        previous = (month - timedelta(days=1)).replace(day=1)
        next_month = (month.replace(day=28) + timedelta(days=4)).replace(day=1)
        end = (next_month.replace(day=28) + timedelta(days=4)).replace(day=1)
        password_hash = hash_password(DEMO_PASSWORD)
        admin = User(id=1, login='admin', password_hash=password_hash, role='ADMIN',
                     is_active=True, must_change_password=False)
        session.add(admin)
        departments = [Department(name=n) for n in ['Logistyka', 'Administracja', 'IT']]
        positions = [Position(name=n) for n in ['Magazynier', 'Specjalista administracji', 'Programista']]
        session.add_all(departments + positions)
        session.flush()
        people = [('Jan', 'Kowalski'), ('Anna', 'Nowak'), ('Piotr', 'Wiśniewski'),
                  ('Maria', 'Wójcik'), ('Tomasz', 'Kowalczyk'), ('Julia', 'Kamińska'),
                  ('Adam', 'Lewandowski'), ('Zofia', 'Zielińska'), ('Paweł', 'Szymański'),
                  ('Natalia', 'Woźniak'), ('Marek', 'Dąbrowski'), ('Ewa', 'Kozłowska')]
        employees = []
        for i, (first, last) in enumerate(people):
            user = User(login=f'pracownik{i+1:02d}', password_hash=password_hash, role='EMPLOYEE',
                        is_active=i != 11, must_change_password=i == 10)
            session.add(user)
            session.flush()
            employee = Employee(user_id=user.id, first_name=first, last_name=last,
                birth_date=date(today.year-24-i*2, 3+i%8, 10+i), hire_date=date(today.year-2, 1, 1),
                email=f'pracownik{i+1:02d}@example.com', phone=f'500100{i:03d}',
                position_id=positions[i%3].id, department_id=departments[i%3].id)
            session.add(employee)
            session.flush()
            employees.append(employee)
        session.add(Department(name='Dział archiwalny', is_active=False))
        session.add(Position(name='Stanowisko archiwalne', is_active=False))
        absence_ranges = {2: (today, today+timedelta(days=2)),
                          4: (today+timedelta(days=3), today+timedelta(days=6)),
                          6: (month-timedelta(days=5), month-timedelta(days=3))}
        for index, (start, finish) in absence_ranges.items():
            session.add(Absence(employee_id=employees[index].id,
                type='SICK_LEAVE' if index == 2 else 'VACATION', date_from=start, date_to=finish,
                note='Przykładowa nieobecność'))
        completed_count = 0
        day = previous
        while day < end:
            if day.weekday() < 5:
                for i, employee in enumerate(employees):
                    if i == 11:
                        continue
                    start = to_utc(datetime.combine(day, time(8)))
                    finish = to_utc(datetime.combine(day, time(16)))
                    session.add(ScheduleEntry(employee_id=employee.id, starts_at=start, ends_at=finish))
                    absent = i in absence_ranges and absence_ranges[i][0] <= day <= absence_ranges[i][1]
                    if day >= today or absent:
                        continue
                    actual_start = start + timedelta(minutes=rng.randint(-12, 12))
                    actual_end = finish + timedelta(minutes=rng.choice([-30, 0, 15, 30, 60]))
                    entry = WorkTimeEntry(employee_id=employee.id, started_at=actual_start, finished_at=actual_end)
                    if completed_count == 0:
                        entry.modified_by = 1
                        entry.correction_note = 'DEMO: korekta zapomnianego zakończenia pracy'
                    session.add(entry)
                    task_start = actual_start + timedelta(minutes=20)
                    task_end = task_start + timedelta(minutes=rng.randint(35, 110))
                    task = Task(position_id=employee.position_id, title=f'Realizacja zlecenia {day:%d.%m} / {i+1}',
                        description='Przykładowe zakończone zadanie do statystyk.', estimated_minutes=90,
                        deadline=finish, priority=rng.choice(['LOW', 'MEDIUM', 'HIGH']), status='COMPLETED',
                        assigned_employee_id=employee.id, created_at=start-timedelta(days=1), completed_at=task_end)
                    session.add(task)
                    session.flush()
                    session.add(TaskTimeEntry(task_id=task.id, employee_id=employee.id,
                        started_at=task_start, finished_at=task_end))
                    completed_count += 1
            day += timedelta(days=1)
        for position in positions:
            for i, title in enumerate(['Kontrola dokumentacji', 'Realizacja pilnego zlecenia', 'Przygotowanie raportu', 'Porządkowanie stanowiska']):
                session.add(Task(position_id=position.id, title=title, description='Dane demonstracyjne. Otwórz podgląd i pobierz zadanie podczas aktywnej pracy.',
                    estimated_minutes=30+i*20, deadline=now+timedelta(days=i-1),
                    priority=['HIGH', 'HIGH', 'MEDIUM', 'LOW'][i], status='TODO', created_at=now-timedelta(days=2)))
            session.add(Task(position_id=position.id, title='Anulowane zlecenie', description='Historia anulowania.',
                estimated_minutes=60, deadline=now, priority='LOW', status='CANCELLED', created_at=now-timedelta(days=2)))
        # A colleague is already working; employee01 remains free to test START and task claiming.
        active = employees[3]
        start = now-timedelta(minutes=40)
        session.add(WorkTimeEntry(employee_id=active.id, started_at=start))
        task = Task(position_id=active.position_id, title='Kompletacja zamówienia DEMO',
            description='Aktywne zadanie pracownika04; zaloguj się na to konto, aby je zakończyć.',
            estimated_minutes=60, deadline=now+timedelta(hours=2), priority='HIGH', status='IN_PROGRESS',
            assigned_employee_id=active.id, created_at=now-timedelta(days=1))
        session.add(task)
        session.flush()
        session.add(TaskTimeEntry(task_id=task.id, employee_id=active.id, started_at=start+timedelta(minutes=5)))
        audit(session, 1, 'DEMO_CREATED', 'Fikcyjne dane demonstracyjne; poprzedni, bieżący i następny miesiąc.')
    return True
