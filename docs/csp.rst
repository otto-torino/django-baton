Content Security Policy
=======================

Baton runs under a nonce based `Content Security Policy <https://docs.djangoproject.com/en/stable/ref/csp/>`_: enable ``django.middleware.csp.ContentSecurityPolicyMiddleware`` and the ``django.template.context_processors.csp`` context processor, and allow ``CSP.NONCE`` in ``script-src`` and ``style-src``.

A complete policy
-----------------

.. code-block:: python

    # settings.py
    from django.utils.csp import CSP

    MIDDLEWARE = [
        # ...
        "django.middleware.csp.ContentSecurityPolicyMiddleware",
    ]

    TEMPLATES = [
        {
            # ...
            "OPTIONS": {
                "context_processors": [
                    # ...
                    "django.template.context_processors.csp",
                ],
            },
        },
    ]

    SECURE_CSP = {
        "default-src": [CSP.SELF],
        "script-src": [CSP.SELF, CSP.NONCE],
        "style-src": [CSP.SELF, CSP.NONCE],
        "style-src-attr": [CSP.UNSAFE_INLINE],
        "img-src": [CSP.SELF, "data:", "https:"],
    }

- ``style-src-attr`` allows the ``style`` attributes that the Django admin and some widgets write in their markup.
- ``img-src`` allows ``data:`` images, which Baton's styles use for some small icons and Baton AI for the images it generates, and ``https:`` images: restrict the latter to your hosts if you can.
- Baton's icons are inline svg and its fonts are the ones of the system: the policy needs no other host for Baton.
- The Analytics tab of the dashboard (``BATON['ANALYTICS']``) embeds Plausible: add its host to ``frame-src`` and ``script-src``, e.g. ``"frame-src": [CSP.SELF, "https://plausible.io"]`` and ``"script-src": [CSP.SELF, CSP.NONCE, "https://plausible.io"]``.

Your templates
--------------

Baton puts the nonce on its scripts and styles (the theme of the admin included). In your templates add the same attribute to the ``<script>`` and ``<style>`` you write, or better load files, which ``'self'`` allows:

.. code-block:: django

    <script{% if csp_nonce is not None %} nonce="{{ csp_nonce }}"{% endif %}>...</script>

The scripts inside the HTML that ``Baton.Modal`` loads from a ``url`` do not run: use its ``onUrlLoaded(modal)`` option instead (see :doc:`javascript`). The adapters of rich text editors for Baton AI belong in static files for the same reason (see :doc:`ai`).

Apps written for django-csp
---------------------------

Third party apps written for `django-csp <https://django-csp.readthedocs.io/>`_ look for the nonce in ``request.csp_nonce`` (django-admin-rangefilter, for instance) and render an empty one with Django's policy. A small middleware, placed after ``ContentSecurityPolicyMiddleware``, exposes it there too:

.. code-block:: python

    from django.middleware.csp import get_nonce


    class RequestCspNonceMiddleware:
        def __init__(self, get_response):
            self.get_response = get_response

        def __call__(self, request):
            request.csp_nonce = get_nonce(request)
            return self.get_response(request)
