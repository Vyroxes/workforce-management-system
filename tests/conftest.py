from datetime import date

import pytest

from app.database import database
from app.database.seed import seed_admin
from app.logic.auth import authenticate_user, change_password
from app.logic.employees import list_catalog, save_catalog, save_employee


@pytest.fixture
def system(tmp_path):
    database.configure_database(tmp_path / "test.db")
    seed_admin()
    initial_admin = authenticate_user("admin", "admin")
    assert initial_admin.user_id == 1 and initial_admin.must_change_password
    admin = change_password(initial_admin, "admin", "Admin secure phrase 123")
    save_catalog(admin, "positions", "Magazynier")
    save_catalog(admin, "positions", "Księgowy")
    save_catalog(admin, "departments", "Operacje")
    positions = {p.name: p.id for p in list_catalog(admin, "positions")}
    department = list_catalog(admin, "departments")[0].id
    employees, actors = [], []
    for i, position in enumerate(["Magazynier", "Magazynier", "Księgowy"]):
        employee = save_employee(admin, dict(first_name=f"Test{i}", last_name="Pracownik",
            email=f"test{i}@example.com", phone="123456789", login=f"test{i}", password="Temporary password 123",
            birth_date=date(1990, 1, 1), hire_date=date(2020, 1, 1),
            position_id=positions[position], department_id=department, is_active=True))
        actor = change_password(authenticate_user(f"test{i}", "Temporary password 123"),
                                "Temporary password 123", "Employee secure phrase 123")
        employees.append(employee)
        actors.append(actor)
    yield dict(admin=admin, employees=employees, actors=actors, positions=positions, department=department)
    database.engine.dispose()
