"""CI only, never on a real database.
Run: STEP=seed|verify python manage.py shell < ../tests/upgrade_check.py"""
import os
from core.models import Agent, AssistanceRequest, Organization, Stock, User

def seed():
    org = Organization.objects.create(name="old", region="r", verified=True)
    person = User.objects.create_user("old-ben", password="Str0ng-pass-99x", role="beneficiary", region="r")
    Stock.objects.create(organization=org, category="food", received=3, available=3)
    AssistanceRequest.objects.create(person=person, category="food", region="r", quantity=1)

def verify():
    assert (Organization.objects.count(), Stock.objects.get().available, AssistanceRequest.objects.count()) == (1, 3, 1)
    assert Agent.objects.count() == 8, Agent.objects.count()
    print("UPGRADE OK")

{"seed": seed, "verify": verify}[os.environ["STEP"]]()
