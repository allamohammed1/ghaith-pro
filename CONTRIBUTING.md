# Contributing

1. Fork the repository and create a branch.
2. Set up the project with the [development guide](docs/DEVELOPMENT.md).
3. Run the tests: `cd django_app && ALLOWED_HOSTS=testserver python manage.py test core`.
4. For interface text, add the English version in `django_app/core/web/i18n.js`.
5. Open a pull request and describe how you verified the change.

Never include real personal data or secrets. Report security issues as described in [SECURITY.md](SECURITY.md).
