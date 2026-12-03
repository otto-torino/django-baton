Tests and Development
=====================

Tests
-----

The ``testapp`` directory is a Django project with Baton, for the development and the tests:

.. code-block:: bash

    cd testapp/app
    python manage.py test app.tests.test_config app.tests.test_views app.tests.test_urls app.tests.test_theme   # unit
    pip install -r ../requirements-e2e.txt && python -m playwright install --with-deps chromium
    python manage.py test app.tests.test_e2e_index app.tests.test_e2e_menu   # end-to-end, with Playwright

The end-to-end tests start their own server, with the data of ``app/fixtures/e2e.json``. The full list is in ``.github/workflows/tests.yml``.

Development
-----------

.. code-block:: bash

    cd testapp
    python3 -m venv .virtualenv && source .virtualenv/bin/activate
    pip install -e .. Django -r test-requirements.txt
    cd app && python manage.py migrate && python manage.py runserver   # user admin, password admin

``BATON_AI_DEMO=1 python manage.py runserver`` shows the stats of Baton AI in the AI tab of the dashboard on made-up data, without an account.

The frontend is in ``baton/static/baton/app`` (Vite, Tailwind CSS 4, plain JavaScript):

.. code-block:: bash

    cd baton/static/baton/app
    npm install
    npm run watch   # rebuild dist/baton.js and dist/baton.css on every change
    npm run dev     # the same, with the server of the testapp
    npm run lint
    npm run build   # the production build

The Python code is type checked with ``PYTHONPATH=. mypy`` from the root; the documentation builds with ``pip install invoke sphinx_rtd_theme && invoke docs``. The screenshots of the documentation are shot on the data of the e2e fixture, the same at each run: ``BATON_DOCS_SCREENSHOTS=1 python manage.py test --noinput app.tests.docs_screenshots`` from ``testapp/app`` writes them in ``docs/screenshots``.

Contributing
------------

Read `CONTRIBUTING.md <https://github.com/otto-torino/django-baton/blob/master/CONTRIBUTING.md>`_ for the code of conduct and the process for submitting pull requests.
