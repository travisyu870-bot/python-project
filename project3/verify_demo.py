"""Exercise the local database through CSRF-protected HTTP views; roll back demo edits."""
from pathlib import Path
import json
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE','Blog.settings')
import django
django.setup()
from django.contrib.auth import get_user_model
from django.db import transaction
from django.test import Client, override_settings
from django.urls import reverse
from blogs.models import BlogPost

ROOT=Path(__file__).resolve().parent


def csrf(browser):
    return browser.cookies['csrftoken'].value


def signed_in(username,password):
    browser=Client(enforce_csrf_checks=True,HTTP_HOST='localhost')
    browser.get(reverse('login'))
    response=browser.post(reverse('login'),{'username':username,'password':password,
        'csrfmiddlewaretoken':csrf(browser),'next':'/'})
    assert response.status_code==302 and '_auth_user_id' in browser.session
    return browser


def main():
    password=os.environ.get('BLOG_DEMO_PASSWORD','BlogDemo2026!')
    observations=[]

    def record(name,response,expected):
        assert response.status_code==expected,(name,response.status_code,expected)
        observations.append({'step':name,'http_status':response.status_code,'expected':expected})

    before=BlogPost.objects.count()
    with override_settings(DEBUG=False),transaction.atomic():
        visitor=Client(enforce_csrf_checks=True,HTTP_HOST='localhost')
        record('signed_out_home',visitor.get('/'),200)
        record('signed_out_read',visitor.get(BlogPost.objects.first().get_absolute_url()),200)
        record('signed_out_add_requires_login',visitor.get(reverse('blogs:new_post')),302)
        author=signed_in('course_admin',password)
        record('author_add_form',author.get(reverse('blogs:new_post')),200)
        record('author_create',author.post(reverse('blogs:new_post'),{
            'title':'临时权限验证文章','text':'通过真实视图创建的临时内容。',
            'csrfmiddlewaretoken':csrf(author)}),302)
        post=BlogPost.objects.get(title='临时权限验证文章')
        assert post.owner.username=='course_admin'
        edit_url=reverse('blogs:edit_post',args=[post.pk])
        record('author_edit_form',author.get(edit_url),200)
        record('author_save_edit',author.post(edit_url,{
            'title':'临时权限验证文章（已修改）','text':'作者修改成功。',
            'csrfmiddlewaretoken':csrf(author)}),302)
        reader=signed_in('reader',password)
        record('another_user_read',reader.get(post.get_absolute_url()),200)
        record('another_user_edit_get_denied',reader.get(edit_url),404)
        record('another_user_edit_post_denied',reader.post(edit_url,{
            'title':'伪造修改','text':'不应写入。','csrfmiddlewaretoken':csrf(reader)}),404)
        post.refresh_from_db()
        assert post.title=='临时权限验证文章（已修改）' and post.text=='作者修改成功。'
        record('missing_csrf_rejected',reader.post(reverse('blogs:new_post'),{'title':'No token','text':'Rejected'}),403)
        record('post_logout',author.post(reverse('logout'),{'csrfmiddlewaretoken':csrf(author)}),302)
        record('after_logout_read',author.get(post.get_absolute_url()),200)
        transaction.set_rollback(True)
    assert BlogPost.objects.count()==before
    result={'django':django.get_version(),'checks':observations,'all_passed':True,
            'non_owner_content_unchanged':True,'temporary_mutations_rolled_back':True,
            'sample_posts_after_checks':before}
    (ROOT/'evidence').mkdir(exist_ok=True)
    (ROOT/'evidence/http_workflow.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    for item in observations:
        print('PASS %-36s HTTP %d'%(item['step'],item['http_status']))
    print('PASS: denied edit did not change data; temporary changes rolled back.')


if __name__=='__main__':
    main()
