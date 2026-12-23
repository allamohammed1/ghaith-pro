"""CI only, never on a real database: creates accounts with a public test password.
Run: python manage.py shell < ../tests/e2e_seed.py"""
from core import services
from core.models import Organization, User

PASSWORD = "Str0ng-pass-99x"

def seed():
    admin = User.objects.create_superuser("e2e-admin", password=PASSWORD)
    org = services.register_organization(admin, "e2e-org", "r")
    services.set_verified(admin, org.pk, True, "ci")
    keeper = services.create_user(admin, "e2e-org-user", PASSWORD, "org", org_id=org.pk)
    services.create_user(admin, "e2e-rev", PASSWORD, "reviewer", region="r")
    person = services.create_user(admin, "e2e-ben", PASSWORD, "beneficiary", region="r")
    services.receive_stock(keeper, "food", 5)
    services.submit(person, "food", quantity=2, description="need", contact="private-phone")

seed()
