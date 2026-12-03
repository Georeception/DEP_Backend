from django import forms


class TiptapWidget(forms.Textarea):
    class Media:
        css = {'all': ('party/css/tiptap-admin.css',)}
        js = ('party/js/tiptap-admin.js',)

    def __init__(self, attrs=None):
        attrs = attrs.copy() if attrs else {}
        attrs['data-tiptap-editor'] = 'true'
        attrs['class'] = f"{attrs.get('class', '')} tiptap-source".strip()
        attrs.setdefault('rows', 16)
        super().__init__(attrs)
