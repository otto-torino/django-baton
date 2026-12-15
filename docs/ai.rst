AI
==

Baton AI (a subscription of `baton.sqrt64.it <https://baton.sqrt64.it>`_) adds to the forms:

- **Translations** of the fields of django-modeltranslation: the button "Translate" fills the empty languages.
- **Corrections:** a button on the right of the text fields (or Ctrl/Cmd + click on the field) proposes a corrected text, with the differences.
- **Summaries** of a field into another (``baton_summarize_fields``).
- **Tag suggestions** for a tag field from the other fields (``baton_tag_suggestion_fields``).
- **Images:** generation, and alt text from the image (``BatonAiImageField``, with a subject to crop around).

Errors and empty answers show as toasts. Native fields need nothing; rich text editors take part through an adapter (django-editor-js brings its own), see `Rich Text Editors`_.

Settings
--------

The AI features need the ``BATON_CLIENT_ID`` and ``BATON_CLIENT_SECRET`` keys of an account at `Baton <https://baton.sqrt64.it>`_ (see the site for more information and pricing), and the ``AI`` key of the configuration dictionary, which enables the features and chooses the model of each one:

.. code-block:: python

    BATON = {
        "BATON_CLIENT_ID": os.getenv("BATON_CLIENT_ID"),
        "BATON_CLIENT_SECRET": os.getenv("BATON_CLIENT_SECRET"),
        "AI": {
            "ENABLE_TRANSLATIONS": True,
            "ENABLE_CORRECTIONS": True,
            "ENABLE_IMAGE_GENERATION": True,
            # an id of the catalog of the service, provider:model (see Models)
            "TRANSLATIONS_MODEL": "infomaniak:vendor/model",
            # the fields with corrections: by default the textareas and the text inputs
            # whose name is not of names, slugs, codes, urls, emails or passwords
            "CORRECTION_SELECTORS": ["textarea", "input[type=text]:not([name*=slug])"],
        },
    }

Baton uses the ``baton.sqrt64.it`` APIs to generate the answers, but the base path of the endpoints can be changed with a setting; in that case you implement the endpoints of the AI features yourself:

.. code-block:: python

    BATON = {
        # ...
        "BATON_AI_API_BASE_PATH": "http://localhost:1323",
        # ...
    }

Models
^^^^^^

Each feature has its model: ``TRANSLATIONS_MODEL``, ``SUMMARIZATIONS_MODEL``, ``CORRECTIONS_MODEL``, ``VISION_MODEL``, ``TAG_SUGGESTIONS_MODEL`` and ``IMAGES_MODEL`` in the ``AI`` settings. The models are the ones of the catalog of the service: Baton asks it which models it offers (``GET /models/`` of ``BATON_AI_API_BASE_PATH``, with the credentials of your subscription; it costs no credit). Different models have different prices, see the `Baton site <https://baton.sqrt64.it>`_.

A model is an id with its provider, as ``infomaniak:vendor/model``; a bare code (``gpt-4o-mini``) works when only one provider has it. A model that is not set is ``gpt-4o-mini``, or ``gpt-image-1.5`` for the images.

.. code-block:: python

    "AI": {
        # ...
        "TRANSLATIONS_MODEL": "infomaniak:vendor/model",
        "CORRECTIONS_MODEL": "gpt-4o-mini",
        # ...
    },

Or give the dotted path of a function which returns them, for instance from a model of your project where the users choose them:

.. code-block:: python

    # settings
    "AI": {
        # ...
        "MODELS": "myapp.ai.models_config",
        # ...
    },

    # myapp/ai.py
    def models_config():
        settings = AISettings.objects.get()
        return {
            "TRANSLATIONS_MODEL": settings.translations_model,
            "CORRECTIONS_MODEL": settings.corrections_model,
        }

To let the users choose a model in a form of yours, take the choices of a feature from the catalog:

.. code-block:: python

    from baton.ai_catalog import get_model_catalog

    class AISettingsForm(forms.ModelForm):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            # (value, label) pairs, the label with the provider
            self.fields["translations_model"].widget = forms.Select(choices=get_model_catalog().choices("TRANSLATIONS"))

The features are ``TRANSLATIONS``, ``SUMMARIZATIONS``, ``CORRECTIONS``, ``VISION``, ``TAG_SUGGESTIONS`` and ``IMAGES``. Keep the choice of a model that left the catalog when the form saves something else: Baton warns about it, it does not replace it.

A model that cannot be used, retired or unknown to the service, stays chosen: Baton never picks another one by itself. A warning below the title of every admin page names the feature and the model, and the buttons of that feature are not shown; the other features keep working.

- The catalog is cached for 900 seconds (``"CATALOG_CACHE_TIMEOUT"``), and its request waits 3 seconds at most (``"CATALOG_TIMEOUT"``).
- When the service does not answer, Baton keeps using the last catalog it got, with a warning, and asks again after 30 seconds; without any catalog, the AI features are off until it answers. With several workers, a shared cache (Redis, the database…) shares that last catalog among them.
- An empty catalog is an answer, not an outage: no model can be used.
- Before calling the service, Baton checks that the model of the request is in the catalog and has the capability of the feature. A request waits 120 seconds at most (``"REQUEST_TIMEOUT"``), and is never retried with another model.

Static models
^^^^^^^^^^^^^

With ``"DYNAMIC_MODELS": False`` in the ``AI`` settings Baton does not ask the service: the models are the ones of the static lists of ``baton.ai.AIModels``, as in Baton 5 by default.

.. code-block:: python

    from baton.ai import AIModels

    "AI": {
        # ...
        "DYNAMIC_MODELS": False,
        "TRANSLATIONS_MODEL": AIModels.BATON_GPT_4O,
        "CORRECTIONS_MODEL": AIModels.BATON_GPT_4O_MINI,
        # ...
    },

The models of ``AIModels``:

.. code-block:: python

    class AIModels:
        BATON_GPT_4O = 'gpt-4o'  # translations, summarizations and corrections
        BATON_GPT_4O_MINI = 'gpt-4o-mini'  # translations, summarizations, corrections and image vision
        BATON_GPT_5_4 = 'gpt-5.4'  # translations, summarizations, corrections and image vision
        BATON_GPT_IMAGE_1_5 = 'gpt-image-1.5'  # images

``BATON_GPT_3_5_TURBO`` and ``BATON_GPT_4_TURBO`` were retired by the provider: a configuration that still asks for them keeps them, and their features are unavailable.

The AI features need ``BATON_CLIENT_ID`` and ``BATON_CLIENT_SECRET``: without them the AI buttons are not shown at all (translations, corrections, summaries, alt texts, image generation and tag suggestions; the subject of a ``BatonAiImageField`` still works). The views behind the buttons answer only to staff members.

Automatic Translations
----------------------

Translations work with the `django-modeltranslation <https://github.com/deschler/django-modeltranslation>`_ package. With ``ENABLE_TRANSLATIONS``, every add and change form with fields to translate gets a ``Translate`` button among the object tools. Clicking it fills all the empty fields that need a translation.

.. important:: The AI may not translate in the right language, and it tries to preserve the HTML but does not always succeed: check the contents before saving.

.. important:: Translating many long texts at once can be slow, so increase the timeout of your web server. The request goes to the Django application, which calls the external service: with a short timeout the application may answer with a 502 error while the external request goes on, and is charged.

Native fields need nothing; rich text editors take part through an adapter (django-editor-js brings its own), see `Rich Text Editors`_.

Corrections
-----------

With ``ENABLE_CORRECTIONS``, every add and change form with text fields (rich text editors included) gets a button on the right of each one (of the whole editor, for a rich text editor), as the tools at the top of the page, to ask the AI for a correction. A Ctrl + click (Cmd + click on macOS) on the field does the same.

When the correction is asked there are two possible results:

- the corrected text is the same as the original one: a check mark appears beside the field, and a toast says there is nothing to correct;
- the corrected text is different from the original one: a dialog shows the differences between the original and the corrected text, and the user can decide to use the corrected text.

The fields with corrections are the ones matching ``CORRECTION_SELECTORS``. The default selectors are ``textarea`` and ``input[type=text]:not(.vDateField):not(.vTimeField):not([name*=name]):not([name*=slug]):not([name*=code]):not([name*=url]):not([name*=email]):not([name*=password]):not([name*=subject_location])``: the text inputs whose name says they are not prose, and the date and time fields, are left out. You can change them in the configuration::

    'AI': {
        'ENABLE_CORRECTIONS': True,
        'CORRECTION_SELECTORS': ["textarea", "input[type=text]:not(.vDateField):not(.vTimeField):not([name*=name]):not([name*=slug]):not([name*=code]):not([name*=url]):not([name*=email]):not([name*=password]):not([name*=subject_location])"],
    },

A field with ``spellcheck="false"`` never gets the correction, whatever the selectors.

Text Summarization
------------------

In your ``ModelAdmin`` classes you can define which fields can be summarized to create a content used to fill other model fields, look at the following example::

    class MyModelAdmin(admin.ModelAdmin):
        # ...
        baton_summarize_fields = {
            "text_it": [{
                "target": "abstract_it",
                "words": 140,
                "useBulletedList": True,
                "language": "it",
            }, {
                "target": "meta_description_it",
                "words": 45,
                "useBulletedList": False,
            }],
        }

You have to specify the target field name. You can also optionally specify the following parameters:

- ``words``: number of words used in the summary (approximate, it will not be followed strictly)
- ``useBulletedList``: if the summary should be in a bulleted list
- ``language``: the language of the summary, default is your default language

The ``words`` and ``useBulletedList`` parameters can be edited in the UI when actually summarizing the text.

With this configuration, a button will appear under each target field (``abstract_it`` and ``meta_description_it``), also when the target lives in another tab than the source, each one opening a dialog with the configuration for that target field.
In this dialog you can edit the ``words`` and ``useBulletedList`` parameters and perform the summarization that will be inserted in the target field.
If the source field is empty, the button shows a toast instead of the dialog.

Native fields need nothing; rich text editors take part through an adapter (django-editor-js brings its own), see `Rich Text Editors`_.

Tag Suggestions
---------------

In your ``ModelAdmin`` classes you can define tag fields that can be completed with AI suggestions based on other fields in the same change form::

    class MyModelAdmin(admin.ModelAdmin):
        # ...
        baton_tag_suggestion_fields = {
            "tags": {
                "source_fields": ["title", "summary", "body"],
                "label_field": "name",
                "max_suggestions": 8,
                "allow_new": True,
            },
        }

The configured field must be a standard Django ``ManyToManyField``. Clicking the generated button sends the configured ``source_fields`` values and the existing tag labels to Baton AI. Existing tags are always preferred and are returned to the browser by id, so the form can select the original related objects instead of creating duplicates. New tag candidates are selectable in the confirmation dialog; when selected, Baton creates the related tag objects server-side before adding them to the form.

You can optionally specify the following parameters:

- ``source_fields``: fields used as context for the suggestions
- ``label_field``: field used as tag label, defaulting to ``name``, ``title``, ``label`` or ``slug`` when available
- ``max_suggestions``: maximum number of suggestions, default is 8
- ``allow_new``: if new tag labels can be suggested, default is ``True``
- ``existing_limit``: maximum number of existing tags sent as candidates, default is 300
- ``preselect_min_confidence``: tag suggestions are always shown, but only those whose AI confidence is at least this value are preselected (checked) in the confirmation dialog, default is ``0.8``. This avoids auto-selecting weakly related tags that the AI sometimes forces; it applies to both existing tags and new tag candidates.

Every suggestion in the confirmation dialog also displays a colored badge with its AI confidence percentage: green for high confidence (``>= 80%``), yellow for medium (``50%`` to ``79%``) and red for low (``< 50%``).

Tag suggestions and new tags always use the project default language (``MODELTRANSLATION_DEFAULT_LANGUAGE``, or the first of ``LANGUAGES``). The language is not configurable per field. New tags are created with the default language label, which is also copied into every other language field so the tag is usable everywhere out of the box; the other languages can be edited or translated manually afterwards.

When ``django-modeltranslation`` is used on the edited model, ``source_fields`` can use the base field names (e.g. ``title``). Baton will try the exact form field first and then the localized variants for the default language and the other project languages (e.g. ``title_en``, ``title_it``).

When ``django-modeltranslation`` is used on the tag model, Baton looks for the default language label field first (e.g. ``name_en``), then falls back to the base label field and other translated values. New tags are created with the default language label copied into all language fields. Deduplication still happens on the tag record id and normalized labels, not only on the displayed string.

Image Generation
----------------

Baton provides a new model field and a new image widget which can be used to generate images from text. The image field can be used as a normal image field, but also a new button will appear near it.
The button will open a dialog where you can set some options, describe the image you want and generate the image. You can then preview the image and if you like it you can save it in the
file field with just one click::

    from baton.fields import BatonAiImageField

    class MyModel(models.Model):
        image = BatonAiImageField(verbose_name=_("immagine"), upload_to="news/")


There is also another way to add the AI image generation functionality to a normal ImageField if you do not want to use the BatonAiImageField model field, in the template of its widget (with the nonce, under a :doc:`Content Security Policy <csp>`)::

    <script{% if csp_nonce is not None %} nonce="{{ csp_nonce }}"{% endif %}>
        Baton.AI.addImageGeneration('{{ widget.name }}');
    </script>


Image generation can be turned off with the ``ENABLE_IMAGE_GENERATION`` AI setting, ``True`` by default: the button disappears and the image generation endpoint refuses the requests, while ``BatonAiImageField`` keeps the alt text generation and the subject location::

    BATON = {
        # ...
        'AI': {
            'ENABLE_IMAGE_GENERATION': False,
        },
    }

Baton also integrates the functionality of `django-subject-imagefield <https://github.com/otto-torino/django-subject-imagefield>`_, so you can specify a ``subject_location`` field that will store the percentage coordinates of the subject of the image. In editing mode a pin appears on the image preview: drag it, or place it with a click or with the arrow keys, to change this position (the subject location field it fills is hidden)::

    from baton.fields import BatonAiImageField

    class MyModel(models.Model):
        image = BatonAiImageField(verbose_name=_("immagine"), upload_to="news/", subject_location_field='subject_location')
        subject_location = models.CharField(max_length=7, default="50,50")

You can configure the width of the preview image through the settings ``IMAGE_PREVIEW_WIDTH`` which by default equals ``200``.

Check the ``django-subject-imagefield`` documentation for more details and properties.

Image Vision
------------

There are two ways to activate image vision functionality in Baton, both allow to generate an alt text for the image through the AI.

The first way is to just use the ``BatonAiImageField`` and define the ``alt_field`` attribute (and optionally ``alt_chars``, ``alt_language``)::

    from baton.fields import BatonAiImageField

    class MyModel(models.Model):
        image = BatonAiImageField(verbose_name=_("immagine"), upload_to="news/", alt_field="image_alt", alt_chars=20, alt_language="en")
        image_alt = models.CharField(max_length=40, blank=True)

This method will work only when images are inside inlines.

The second method consists in defining in the ``ModelAdmin`` classes which images can be described in order to generate an alt text, look at the following example::

    class MyModelAdmin(admin.ModelAdmin):
        # ...
        baton_vision_fields = {
            "#id_image": [{ # key must be a selector (useful for inlines)
                "target": "image_alt", # target should be the name of a field of the same model
                "chars": 80,
                "language": "en",
            }],
        }

You have to specify the target field name. You can also optionally specify the following parameters:

- ``chars``: max number of characters used in the alt description (approximate, it will not be followed strictly, default is 100)
- ``language``: the language of the summary, default is your default language

With this configuration, one (the number of targets) button will appear near the ``image`` field, clicking it the calculated image alt text will be inserted in the ``image_alt`` field.


Stats
-----

``{% baton_ai_stats %}`` shows the use of Baton AI in the last 15 days: the credit left, the cost of each day as a bar stacked by feature (the details of the day on hover), the requests and the cost of each feature, and the models in use. Put it in a tab of the dashboard (``DASHBOARD_TABS``, see :doc:`navigation`), better a lazy one, as the stats are a request to the service, or in a template of your own:

.. code-block:: django

    {% load baton_tags %}
    {% baton_ai_stats %}

.. image:: screenshots/ai-stats-light.png
   :alt: The stats of Baton AI: the cost of each day stacked by feature, and the requests and the cost of each feature

The server asks the service for the stats (``BATON_AI_API_BASE_PATH``) each time the widget is drawn, waiting ``AI['STATS_TIMEOUT']`` seconds at most (5), and draws the chart itself: the widget loads no script.

Rich Text Editors
-----------------

Baton AI reads and writes the value of every field it works on. Native inputs and textareas need nothing. A rich text editor keeps its content elsewhere (an iframe, its own model, a JSON of blocks), so it takes part through an **editor adapter**: a small object that tells Baton which fields the editor manages and how to read and write them. Baton has no adapter built in.

Editor.js (recommended)
^^^^^^^^^^^^^^^^^^^^^^^

`django-editor-js <https://github.com/otto-torino/django-editor-js>`_ (``dj-editor-js`` on PyPI) is the editor we recommend with Baton, and the only one that works out of the box: its widget loads its own adapter, so translations, corrections and summaries work on its fields with nothing to configure. Install both apps and enable the AI::

    INSTALLED_APPS = [
        "baton",
        "editor_js",
        # ...
        "baton.autodiscover",
    ]

    BATON = {
        "BATON_CLIENT_ID": os.getenv("BATON_CLIENT_ID"),
        "BATON_CLIENT_SECRET": os.getenv("BATON_CLIENT_SECRET"),
        "AI": {
            "ENABLE_TRANSLATIONS": True,
            "ENABLE_CORRECTIONS": True,
        },
    }

Then use an ``EditorJSField`` on your model (translatable with ``django-modeltranslation``, or as a summarization target) and the AI buttons appear as for any other field. The adapter converts the blocks of Editor.js to HTML and back, so the AI sees clean prose; blocks without text (images, tables, embeds…) are not sent to the AI.

The editor runs in an iframe that loads the stylesheets of your site (``EDITOR_JS["CSS_FILES"]``), so the content looks as it will on the site. For the same reason it keeps the colors of the site in the dark theme of Baton: if the site is light only, so is the editor.

Other editors: write an adapter
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

An adapter is a plain object::

    Baton.AI.registerEditorAdapter({
      // a label, for debugging
      name: 'my-editor',
      // the ids of the fields the editor manages (the ids of their textareas)
      getFields: () => [],
      // the content of a field, or undefined if the editor does not manage it
      getValue: (fieldId) => undefined,
      // sets the content: true if the editor manages the field, false otherwise
      setValue: (fieldId, value) => false,
      // shows the check mark (an Element) of a field found correct: true if handled; asked only
      // when the correction button is not there, without getWidget
      setCorrect: (fieldId, mark) => false,
      // optional: the element wrapping the editor, or null; the AI buttons of the field go after it,
      // the correction button on its right
      getWidget: (fieldId) => null,
      // optional: a row under the editor, or null; the AI buttons of the field go at its start
      getFooter: (fieldId) => null,
    })

Adapters are asked in the order they were registered, and the first one that manages a field answers. The fields are asked for every time, so an editor that starts after Baton, as most do, is seen too.

Where to load an adapter
^^^^^^^^^^^^^^^^^^^^^^^^

Put the adapter in a **static file** and load it with the ``Media`` of the admin that uses the editor. The testapp does so for TinyMCE, on the description of the categories::

    # news/admin.py
    from tinymce.widgets import TinyMCE


    @admin.register(Category)
    class CategoryAdmin(admin.ModelAdmin):
        formfield_overrides = {models.TextField: {"widget": TinyMCE(attrs={"cols": 80, "rows": 12})}}

        class Media:
            js = ("app/tinymce_baton_adapter.js",)

.. code-block:: javascript

    // app/static/app/tinymce_baton_adapter.js
    (function () {
      'use strict'

      const editor = (fieldId) => (window.tinyMCE ? window.tinyMCE.get(fieldId) : null)

      window.Baton.AI.registerEditorAdapter({
        name: 'tinymce',
        getFields: () => (window.tinyMCE ? window.tinyMCE.get().map((instance) => instance.id) : []),
        getValue: (fieldId) => editor(fieldId)?.getContent(),
        setValue: (fieldId, value) => {
          if (!editor(fieldId)) return false
          editor(fieldId).setContent(value)
          return true
        },
        setCorrect: (fieldId, mark) => {
          if (!editor(fieldId)) return false
          document.getElementById(fieldId).parentElement.after(mark)
          return true
        },
        getWidget: (fieldId) => (editor(fieldId) ? editor(fieldId).getContainer() : null),
      })
    })()

Why a static file in the ``Media``:

- **It works under a Content Security Policy.** A CSP blocks an inline ``<script>`` unless it carries the nonce of the request; a static file is allowed by ``script-src 'self'``.
- **It loads only where the editor is.** The other pages neither download it nor register an adapter that would find nothing.
- **No template to override.** Baton loads its script in the ``<head>``, before the ``extrahead`` block where Django puts the media of the form, so ``window.Baton`` exists when the file runs.
- **It loads once.** Django merges the media of a page: an adapter listed by an admin and by its inlines, or by two widgets, is loaded a single time.

If you write the widget of the editor, put the adapter in the ``Media`` of the widget instead, as django-editor-js does: every form with the widget gets it, and nobody has to remember it. Since such a widget may also be used outside Baton, the file then registers only when Baton is there::

    if (window.Baton?.AI) window.Baton.AI.registerEditorAdapter(adapter)

If the editor is on almost every page, the file can also be loaded for the whole admin, from your ``admin/base_site.html`` (still as a file, not inline)::

    {% extends "admin/base_site.html" %}
    {% load static %}

    {% block extrahead %}
      {{ block.super }}
      <script src="{% static 'app/my_editor_baton_adapter.js' %}"></script>
    {% endblock %}

To check that an adapter works, open a form with the editor and ask Baton in the console of the browser::

    Baton.AI.getEditorAdapters().map((adapter) => adapter.name) // ['tinymce']
    Baton.AI.getEditorFields() // ['id_description']

An adapter for django-ckeditor (CKEditor 4), to put in a static file as above:

.. code-block:: javascript

    (function () {
      'use strict'

      const instance = (fieldId) => (window.CKEDITOR ? window.CKEDITOR.instances[fieldId] : null)
      const widget = (fieldId) => (instance(fieldId) ? document.getElementById(fieldId).closest('.django-ckeditor-widget') : null)

      window.Baton.AI.registerEditorAdapter({
        name: 'ckeditor',
        getFields: () => (window.CKEDITOR ? Object.keys(window.CKEDITOR.instances) : []),
        getValue: (fieldId) => instance(fieldId)?.getData(),
        setValue: (fieldId, value) => {
          if (!instance(fieldId)) return false
          instance(fieldId).setData(value)
          return true
        },
        setCorrect: (fieldId, mark) => {
          if (!widget(fieldId)) return false
          widget(fieldId).after(mark)
          return true
        },
        getWidget: widget,
      })
    })()

Baton 5 had ``Baton.AI.*Hook`` functions for this, defined in an inline script of ``admin/base_site.html``: they are gone, see the `migration guide <https://github.com/otto-torino/django-baton/blob/6.0.0b10/MIGRATION.md>`_ for how each one becomes a method of an adapter.
