from django.contrib import admin
from .models import BlogPost


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ['title', 'owner', 'date_added']
    search_fields = ['title', 'text']
    readonly_fields = ['owner', 'date_added']
    fields = ['title', 'text', 'owner', 'date_added']

    def get_queryset(self, request):
        return super().get_queryset(request).filter(owner=request.user).select_related('owner')

    def save_model(self, request, obj, form, change):
        if not change:
            obj.owner = request.user
        super().save_model(request, obj, form, change)

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (obj is None or obj.owner_id == request.user.pk)

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and (obj is None or obj.owner_id == request.user.pk)

admin.site.site_header = '学习手记 · 管理'
admin.site.site_title = '学习手记管理'
admin.site.index_title = '内容管理'
