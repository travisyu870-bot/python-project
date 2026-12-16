from django import forms
from .models import BlogPost


class BlogPostForm(forms.ModelForm):
    class Meta:
        model = BlogPost
        fields = ['title', 'text']
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': '给这篇记录起个标题', 'autofocus': True}),
            'text': forms.Textarea(attrs={'rows': 13, 'placeholder': '写下过程、问题和收获……'}),
        }
