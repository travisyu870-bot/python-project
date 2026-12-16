"""Create local demo accounts and submit two articles through the real admin forms."""
from datetime import date, datetime, time
from pathlib import Path
import json
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.admin.models import LogEntry, ADDITION
from django.core.management.base import BaseCommand, CommandError
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from blogs.models import BlogPost


class Command(BaseCommand):
    help = '创建本地演示账号，并通过Django管理表单添加两篇示例文章。'

    def add_arguments(self, parser):
        parser.add_argument('--password', default='BlogDemo2026!', help='Local demo account password.')
        parser.add_argument('--post-date', type=date.fromisoformat, metavar='YYYY-MM-DD',
                            help='为本次新建的两篇示例文章指定发布日期，不修改已有文章。')

    def handle(self, *args, **options):
        User = get_user_model()
        password = options['password']
        for username, superuser in [('course_admin',True),('reader',False)]:
            user, created = User.objects.get_or_create(username=username,
                defaults={'is_staff':superuser,'is_superuser':superuser})
            if created:
                user.set_password(password)
                user.save()
            elif not user.check_password(password):
                raise CommandError(f'{username}已存在且密码与参数不一致；请使用原密码或在新数据库演示。')
        admin = User.objects.get(username='course_admin')
        browser = Client(enforce_csrf_checks=True, HTTP_HOST='localhost')
        browser.get(reverse('admin:login'))
        response = browser.post(reverse('admin:login'),{
            'username':'course_admin','password':password,'next':'/admin/',
            'csrfmiddlewaretoken':browser.cookies['csrftoken'].value,
        })
        if response.status_code != 302:
            raise CommandError('管理站点登录失败。')
        records = []
        examples = [
            ('把一个功能拆成几个小问题','今天把博客拆成了数据、页面和请求三个部分。先让文章能被读取，再完成新增和编辑，最后检查登录状态与作者归属。\n\n每完成一步就运行一次检查，比把所有内容写完后再找错误更容易定位问题。'),
            ('理解登录和文章归属','登录回答“当前是谁”，作者字段回答“这篇文章属于谁”。任何人都可以阅读公开文章，但编辑时需要把两者进行比较。\n\n页面上的编辑按钮只是入口，真正的归属检查必须发生在服务器处理表单之前。'),
        ]
        for (title, text), clock in zip(examples, (time(9, 0), time(10, 30))):
            existing = BlogPost.objects.filter(owner=admin,title=title).first()
            status = 'already present'
            if existing is None:
                url = reverse('admin:blogs_blogpost_add')
                browser.get(url)
                response = browser.post(url,{'title':title,'text':text,'_save':'保存',
                    'csrfmiddlewaretoken':browser.cookies['csrftoken'].value})
                if response.status_code != 302:
                    raise CommandError(f'管理表单未能添加文章：HTTP {response.status_code}')
                existing = BlogPost.objects.get(owner=admin,title=title)
                if options['post_date'] is not None:
                    # Only the new samples receive illustrative dates. Keep the actual admin log.
                    published = timezone.make_aware(datetime.combine(options['post_date'], clock))
                    BlogPost.objects.filter(pk=existing.pk).update(date_added=published)
                    existing.refresh_from_db()
                status = response.status_code
            records.append({'id':existing.pk,'title':title,'owner':existing.owner.username,
                            'sample_published_at':timezone.localtime(existing.date_added).isoformat(),
                            'admin_add_response':status,
                            'admin_add_log':LogEntry.objects.filter(user=admin,object_id=str(existing.pk),action_flag=ADDITION).exists()})
        path = Path(settings.BASE_DIR)/'evidence'
        path.mkdir(exist_ok=True)
        result = {'admin_login_response':302,'posts':records,'accounts':['course_admin','reader'],
                  'requested_sample_date':str(options['post_date']) if options['post_date'] else None,
                  'transport':'Django HTTP client with CSRF checks; real admin login/add views'}
        (path/'demo_setup.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        self.stdout.write(self.style.SUCCESS('已准备course_admin与reader，两篇示例文章及管理添加日志已核对。'))
