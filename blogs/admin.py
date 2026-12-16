from django.contrib import admin

from .models import BlogPost


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "date_added")
    fields = ("title", "text")
    search_fields = ("title", "text")

    def save_model(self, request, obj, form, change):
        # 仅在新增时指定作者，编辑已有文章时保留原归属。
        if not change:
            obj.owner = request.user
        super().save_model(request, obj, form, change)

    def has_change_permission(self, request, obj=None):
        # 未指定文章时只检查后台权限；指定文章后，超级用户也只能修改自己的文章。
        return super().has_change_permission(request, obj) and (
            obj is None or obj.owner_id == request.user.pk
        )

    def has_delete_permission(self, request, obj=None):
        return False
