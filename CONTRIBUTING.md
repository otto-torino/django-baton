# Contributing

Contributions are welcome, and they are greatly appreciated! Every
little bit helps, and credit will always be given.

You can contribute in many ways:

## Types of Contributions

### Report Bugs

Report bugs at https://github.com/otto-torino/django-baton/issues.

If you are reporting a bug, please include:

* Your operating system name and version.
* Any details about your local setup that might be helpful in troubleshooting.
* Detailed steps to reproduce the bug.

### Fix Bugs

Look through the GitHub issues for bugs. Anything tagged with "bug"
is open to whoever wants to implement it.

### Implement Features

Look through the GitHub issues for features. Anything tagged with "feature"
is open to whoever wants to implement it.

### Write Documentation

Django Baton could always use more documentation, whether as part of the 
official Django Lineup docs, in docstrings, or even on the web in blog posts,
articles, and such.

### Submit Feedback

The best way to send feedback is to comment in the discussions page at https://github.com/otto-torino/django-baton/discussions.

If you are proposing a feature:

* Explain in detail how it would work.
* Keep the scope as narrow as possible, to make it easier to implement.
* Remember that this is a volunteer-driven project, and that contributions
  are welcome :)

## Get Started!

Ready to contribute? Here's how to set up `django-baton` for local development.

1. Fork the `django-baton` repo on GitHub.
2. Clone your fork locally::

    $ git clone git@github.com:your_name_here/django-baton.git

3. Install your local copy in a virtualenv, with the test app (log in as admin / admin, or create a superuser):

    ```
    $ cd testapp
    $ python3 -m venv .virtualenv
    $ source .virtualenv/bin/activate
    $ pip install -e ..
    $ pip install Django -r test-requirements.txt
    $ cd app
    $ python manage.py migrate
    $ python manage.py runserver
    ```

    The admin loads the compiled bundle (`baton/static/baton/app/dist/`). To work on the frontend, rebuild it while you change it, and run the test app at the same time:

    ```
    $ cd baton/static/baton/app
    $ npm install
    $ npm run dev
    ```

    `npm run dev` rebuilds `dist/baton.js` and `dist/baton.css` at each change (Vite) and starts the test app: reload the page to see them.

4. Create a branch for local development::

    ```
    $ git checkout -b name-of-your-bugfix-or-feature
    ```

   Now you can make your changes locally.

5. When you're done making changes, check them: lint and build the frontend, type check the Python, and run the tests (the end-to-end ones drive a browser with Playwright: `pip install -r ../requirements-e2e.txt` and `python -m playwright install chromium` once). The modules the CI runs are listed in `.github/workflows/tests.yml`.

    ```
    $ cd baton/static/baton/app && npm run lint && npm run build && cd -
    $ PYTHONPATH=. mypy
    $ cd testapp/app
    $ python manage.py test --noinput app.tests.test_config app.tests.test_views app.tests.test_urls
    $ python manage.py test --noinput app.tests.test_e2e_index app.tests.test_e2e_menu
    ```

6. Commit your changes and push your branch to GitHub::

    ```
    $ git add .
    $ git commit -m "Your detailed description of your changes."
    $ git push origin name-of-your-bugfix-or-feature
    ```

7. Submit a pull request through the GitHub website.

## Pull Request Guidelines

Before you submit a pull request, check that it meets these guidelines:

1. The pull request should include tests.
2. Python code should follow PEP8 and be fully typed (`mypy` is strict on `baton/`); JavaScript code should pass `npm run lint`.
3. If the pull request adds functionality, the docs should be updated: the
   README and the pages in `docs/`, and `MIGRATION.md` for a change that
   breaks something.
4. Baton 6 supports Django 6.1 and later, on Python 3.12 and later: the CI
   (GitHub Actions) runs the tests on each pull request. Fixes for Baton 5 go
   to the `5.x` branch.
