AI
==

Starting from 4.0.0, the new AI functionalities are available:

- Automatic translations with django-modeltranslation
- Text corrections
- Text summarization
- Tag suggestions
- Image generation
- Image vision (alt text generation)

You can choose which AI model to use for each functionality, see the Configuration section.

Automatic Translations
----------------------

In the configuration section you can specify if you want to enable the automatic translation with django-modeltranslation. If you enable it, the functionality will be activated sitewide.
In every add/change form page which contains fields that need to be translated, the ``Translate`` button will appear in the ``object tools`` position.

Clicking it all the empty fields that need a translations will be filled with the translation fetched.

Native fields need nothing; rich text editors take part through an adapter (django-editor-js brings its own), see the Rich Text Editors section below.

Corrections
-----------

In the configuration section you can specify if you want to enable the corrections feature. If you enable it, the functionality will be activated sitewide.
In every add/change form page which contains text fields (also rich text editors), an icon will appear near the label to trigger the AI correction.
See the Rich Text Editors section below.

When triggering the correction there are two possible results:

- the corrected text is the same as the original one: nothing happens, only a green check icon appears near the field
- the corrected text is different from the original one: a modal is shown with the diff between the original and the corrected text, and the user can decide to use the corrected text.

The default selectors are `textarea` and `input[type=text]:not(.vDateField):not(.vTimeField):not([name*=name]):not([name*=slug]):not([name*=code]):not([name*=url]):not([name*=email]):not([name*=password]):not([name*=subject_location])`, you can change them in the configuration:::

    ...
    'AI': {
        'ENABLE_CORRECTIONS': True,
        'CORRECTION_SELECTORS': ["textarea", "input[type=text]:not(.vDateField):not(.vTimeField):not([name*=name]):not([name*=slug]):not([name*=code]):not([name*=url]):not([name*=email]):not([name*=password]):not([name*=subject_location])"],
    },
    ...


There is another way to trigger the correction in cases the label is not visible: ctrl + left mouse click on the field.

Text Summarization
------------------

In your ``ModelAdmin`` classes you can define which fields can be summarized to create a content used to fill other model fields, look at the following example:::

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

You have to specify the target field name. You can also optionally specify the follwing parameters:

- ``words``: number of words used in the summary (approximate, it will not be followed strictly)
- ``useBulletedList``: if the summary should be in a bulleted list
- ``language``: the language of the summary, default is your default language

The ``words`` and ``useBulletedList`` parameters can be edited int the UI when actually summarizing the text.

With this configuration, a button will appear under each target field (``abstract_it`` and ``meta_description_it``), also when the target lives in another tab than the source, each one opening a modal dialog with the configuration for that target field.
In this modal you can edit the ``words`` and ``useBulletedList`` parameters and perform the summarization that will be inserted in the target field.
If the source field is empty, the button shows an alert instead of the modal.

Native fields need nothing; rich text editors take part through an adapter (django-editor-js brings its own), see the Rich Text Editors section below.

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

The configured field must be a standard Django ``ManyToManyField``. Clicking the generated button sends the configured ``source_fields`` values and the existing tag labels to Baton AI. Existing tags are always preferred and are returned to the browser by id, so the form can select the original related objects instead of creating duplicates. New tag candidates are selectable in the confirmation modal; when selected, Baton creates the related tag objects server-side before adding them to the form.

You can optionally specify the following parameters:

- ``source_fields``: fields used as context for the suggestions
- ``label_field``: field used as tag label, defaulting to ``name``, ``title``, ``label`` or ``slug`` when available
- ``max_suggestions``: maximum number of suggestions, default is 8
- ``allow_new``: if new tag labels can be suggested, default is ``True``
- ``existing_limit``: maximum number of existing tags sent as candidates, default is 300
- ``preselect_min_confidence``: tag suggestions are always shown, but only those whose AI confidence is at least this value are preselected (checked) in the confirmation modal, default is ``0.8``. This avoids auto-selecting weakly related tags that the AI sometimes forces; it applies to both existing tags and new tag candidates.

Every suggestion in the confirmation modal also displays a colored badge with its AI confidence percentage: green for high confidence (``>= 80%``), yellow for medium (``50%`` to ``79%``) and red for low (``< 50%``).

Tag suggestions and new tags always use the project default language (``MODELTRANSLATION_DEFAULT_LANGUAGE``, or the first of ``LANGUAGES``). The language is not configurable per field. New tags are created with the default language label, which is also copied into every other language field so the tag is usable everywhere out of the box; the other languages can be edited or translated manually afterwards.

When ``django-modeltranslation`` is used on the edited model, ``source_fields`` can use the base field names (e.g. ``title``). Baton will try the exact form field first and then the localized variants for the default language and the other project languages (e.g. ``title_en``, ``title_it``).

When ``django-modeltranslation`` is used on the tag model, Baton looks for the default language label field first (e.g. ``name_en``), then falls back to the base label field and other translated values. New tags are created with the default language label copied into all language fields. Deduplication still happens on the tag record id and normalized labels, not only on the displayed string.

Image Generation
----------------

Baton provides a new model field and a new image widget which can be used to generate images from text. The image field can be used as a normal image field, but also a new button will appear near it. 
The button will open a modal where you can set some options, describe the image you want and generate the image. You can then preview the image and if you like it you can save it in the 
file field with just one click.::

    from baton.fields import BatonAiImageField

    class MyModel(models.Model):
        image = BatonAiImageField(verbose_name=_("immagine"), upload_to="news/")


There is also another way to add the AI image generation functionality to a normal ImageField if you do not want to use the BatonAiImageField model field:::

    <script>
        Baton.AI.addImageGeneration('{{ widget.name }}');
    </script>


Image generation can be turned off with the ``ENABLE_IMAGE_GENERATION`` AI setting, ``True`` by default: the button disappears and the image generation endpoint refuses the requests, while ``BatonAiImageField`` keeps the alt text generation and the subject location::

    BATON = {
        # ...
        'AI': {
            'ENABLE_IMAGE_GENERATION': False,
        },
    }

Baton also integrates the functionality of `django-subject-imagefield <https://github.com/otto-torino/django-subject-imagefield>`_, so you can specify a `subject_location` field that will store the percentage coordinated of the subject of the image, and in editing mode a point will appear on the image preview in order to let you change this position::

    from baton.fields import BatonAiImageField

    class MyModel(models.Model):
        image = BatonAiImageField(verbose_name=_("immagine"), upload_to="news/", subject_location_field='subject_location')
        subject_location = models.CharField(max_length=7, default="50,50")

You can configure the width of the preview image through the settings ``IMAGE_PREVIEW_WIDTH`` which by default equals ``200``.

Check the ``django-subject-imagefield`` documentation for more details and properties.

Image Vision
------------

There are two ways to activate image vision functionality in Baton, both allow to generate an alt text for the image through the AI.

The first way is to just use the ``BatonAiImageField`` and define the ``alt_field`` attribute (an optionally ``alt_chars``, ``alt_language``)::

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

You have to specify the target field name. You can also optionally specify the follwing parameters:

- ``chars``: max number of characters used in the alt description (approximate, it will not be followed strictly, default is 100)
- ``language``: the language of the summary, default is your default language

With this configuration, one (the number of targets) button will appear near the ``image`` field, clicking it the calculated image alt text will be inserted in the ``image_alt`` field.


Stats
----------------

Baton provides a new widget which can be used to display stats about AI usage. Just include it in your admin index template:::

    {% load baton_tags %}
    {% baton_ai_stats %}

.. image:: images/baton-ai-stats.png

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
      // shows the check mark (an Element) of a field found correct: true if handled
      setCorrect: (fieldId, mark) => false,
      // optional: the element wrapping the editor, or null; the AI buttons of the field go after it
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

Baton 5 had ``Baton.AI.*Hook`` functions for this, defined in an inline script of ``admin/base_site.html``: they are gone, see ``MIGRATION.md`` for how each one becomes a method of an adapter.
