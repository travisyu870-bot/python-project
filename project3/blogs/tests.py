from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.contrib.admin.models import LogEntry, ADDITION
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone
from .forms import BlogPostForm
from .models import BlogPost

User = get_user_model()
PASSWORD = 'CourseTests2026!'


class BlogWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = User.objects.create_user('alice', password=PASSWORD)
        cls.bob = User.objects.create_user('bob', password=PASSWORD)
        cls.admin = User.objects.create_superuser('admin', password=PASSWORD)
        cls.older = BlogPost.objects.create(title='Alice public post', text='First paragraph.\nSecond paragraph.', owner=cls.alice)
        cls.newer = BlogPost.objects.create(title='Bob public post', text='Another public note.', owner=cls.bob)
        BlogPost.objects.filter(pk=cls.older.pk).update(date_added=timezone.now()-timedelta(days=1))

    def test_anonymous_home_shows_posts_from_both_users_in_date_order(self):
        response = self.client.get(reverse('blogs:index'))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertLess(html.index(self.older.title), html.index(self.newer.title))

    def test_home_orders_by_time_even_when_creation_ids_disagree(self):
        # An older post imported later should still be first. Ties keep insertion order.
        imported = BlogPost.objects.create(title='Imported note', text='Earlier', owner=self.bob)
        same_time = BlogPost.objects.create(title='Same moment', text='Also public', owner=self.alice)
        earlier = timezone.now() - timedelta(days=2)
        BlogPost.objects.filter(pk__in=[imported.pk, same_time.pk]).update(date_added=earlier)
        self.client.force_login(self.alice)
        response = self.client.get(reverse('blogs:index'))
        html = response.content.decode()
        titles = [imported.title, same_time.title, self.older.title, self.newer.title]
        positions = [html.index(title) for title in titles]
        self.assertEqual(positions, sorted(positions))

    def test_anonymous_detail_is_public(self):
        self.assertContains(self.client.get(self.older.get_absolute_url()), 'First paragraph.')

    def test_signed_in_reader_still_sees_every_users_posts(self):
        self.client.force_login(self.alice)
        response=self.client.get(reverse('blogs:index'))
        self.assertContains(response, 'Bob public post')
        self.assertContains(response, reverse('blogs:edit_post',args=[self.older.pk]))
        self.assertNotContains(response, reverse('blogs:edit_post',args=[self.newer.pk]))

    def test_anonymous_add_get_requires_login(self):
        response=self.client.get(reverse('blogs:new_post'))
        self.assertEqual(response.status_code,302)
        self.assertIn('/accounts/login/?next=',response.url)

    def test_anonymous_add_post_cannot_create(self):
        self.assertEqual(self.client.post(reverse('blogs:new_post'),{'title':'Denied','text':'No login'}).status_code,302)
        self.assertEqual(BlogPost.objects.count(),2)

    def test_anonymous_edit_get_and_post_require_login(self):
        url=reverse('blogs:edit_post',args=[self.older.pk])
        for method in (self.client.get,self.client.post):
            self.assertEqual(method(url).status_code,302)

    def test_add_and_edit_use_separate_templates(self):
        self.client.force_login(self.alice)
        self.assertTemplateUsed(self.client.get(reverse('blogs:new_post')),'blogs/new_post.html')
        self.assertTemplateUsed(self.client.get(reverse('blogs:edit_post',args=[self.older.pk])),'blogs/edit_post.html')

    def test_owner_is_assigned_on_server_when_client_forges_owner(self):
        self.client.force_login(self.alice)
        response=self.client.post(reverse('blogs:new_post'),{'title':'New note','text':'New content','owner':self.bob.pk})
        record=BlogPost.objects.get(title='New note')
        self.assertRedirects(response,record.get_absolute_url())
        self.assertEqual(record.owner,self.alice)

    def test_owner_can_edit_but_cannot_transfer_ownership_in_form(self):
        self.client.force_login(self.alice)
        old_date=BlogPost.objects.get(pk=self.older.pk).date_added
        response=self.client.post(reverse('blogs:edit_post',args=[self.older.pk]),
                                  {'title':'Edited','text':'Updated text','owner':self.bob.pk})
        self.older.refresh_from_db()
        self.assertRedirects(response,self.older.get_absolute_url())
        self.assertEqual((self.older.title,self.older.text,self.older.owner_id),('Edited','Updated text',self.alice.pk))
        self.assertEqual(self.older.date_added,old_date)

    def test_other_user_edit_get_returns_404(self):
        self.client.force_login(self.bob)
        self.assertEqual(self.client.get(reverse('blogs:edit_post',args=[self.older.pk])).status_code,404)

    def test_other_user_edit_post_is_rejected_before_form_binding(self):
        self.client.force_login(self.bob)
        with patch('blogs.views.BlogPostForm') as form:
            response=self.client.post(reverse('blogs:edit_post',args=[self.older.pk]),{'title':'Forged','text':'Overwrite'})
            self.assertEqual(response.status_code,404)
            form.assert_not_called()
        self.older.refresh_from_db()
        self.assertEqual(self.older.title,'Alice public post')

    def test_superuser_does_not_bypass_public_edit_owner_check(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse('blogs:edit_post',args=[self.older.pk]),{'title':'No','text':'No'}).status_code,404)

    def test_missing_post_is_404(self):
        self.assertEqual(self.client.get(reverse('blogs:post',args=[999999])).status_code,404)
        self.client.force_login(self.alice)
        self.assertEqual(self.client.get(reverse('blogs:edit_post',args=[999999])).status_code,404)

    def test_blank_post_is_not_saved(self):
        self.client.force_login(self.alice)
        response=self.client.post(reverse('blogs:new_post'),{'title':'  ','text':'  '})
        self.assertEqual(response.status_code,200)
        self.assertTrue(response.context['form'].errors)
        self.assertEqual(BlogPost.objects.count(),2)

    def test_title_max_length_is_validated(self):
        self.assertFalse(BlogPostForm(data={'title':'x'*201,'text':'Body'}).is_valid())

    def test_invalid_edit_does_not_change_existing_post(self):
        self.client.force_login(self.alice)
        response=self.client.post(reverse('blogs:edit_post',args=[self.older.pk]),{'title':'','text':'Changed'})
        self.assertEqual(response.status_code,200)
        self.older.refresh_from_db()
        self.assertEqual(self.older.title,'Alice public post')

    def test_post_text_is_escaped(self):
        self.older.text='<script>alert(1)</script>'
        self.older.save()
        response=self.client.get(self.older.get_absolute_url())
        self.assertNotContains(response,'<script>')
        self.assertContains(response,'&lt;script&gt;')

    def test_new_post_requires_csrf_token(self):
        browser=Client(enforce_csrf_checks=True)
        browser.force_login(self.alice)
        self.assertEqual(browser.post(reverse('blogs:new_post'),{'title':'No token','text':'Rejected'}).status_code,403)

    def test_real_login_and_post_logout(self):
        response=self.client.post(reverse('login'),{'username':'alice','password':PASSWORD,'next':'/'})
        self.assertRedirects(response,'/')
        self.assertEqual(self.client.session['_auth_user_id'],str(self.alice.pk))
        self.assertEqual(self.client.get(reverse('logout')).status_code,405)
        self.assertRedirects(self.client.post(reverse('logout')),'/')
        self.assertNotIn('_auth_user_id',self.client.session)

    def test_login_rejects_external_next_url(self):
        response=self.client.post(reverse('login'),{'username':'alice','password':PASSWORD,'next':'https://example.com/steal'})
        self.assertEqual(response.status_code,302)
        self.assertEqual(response.url,'/')

    def test_register_creates_account_and_signs_in(self):
        response=self.client.post(reverse('register'),{'username':'carol','password1':PASSWORD,'password2':PASSWORD})
        self.assertRedirects(response,'/')
        self.assertEqual(self.client.session['_auth_user_id'],str(User.objects.get(username='carol').pk))

    def test_duplicate_username_is_rejected(self):
        response=self.client.post(reverse('register'),{'username':'alice','password1':PASSWORD,'password2':PASSWORD})
        self.assertEqual(response.status_code,200)
        self.assertTrue(response.context['form'].errors)

    def test_admin_can_add_two_posts_and_owner_is_recorded(self):
        self.client.force_login(self.admin)
        for i in range(2):
            response=self.client.post(reverse('admin:blogs_blogpost_add'),{'title':f'Admin post {i}','text':'Admin form submission','_save':'Save'})
            self.assertEqual(response.status_code,302)
        self.assertEqual(BlogPost.objects.filter(owner=self.admin).count(),2)
        self.assertEqual(LogEntry.objects.filter(user=self.admin,action_flag=ADDITION).count(),2)

    def test_admin_cannot_edit_another_users_post(self):
        self.client.force_login(self.admin)
        self.client.post(reverse('admin:blogs_blogpost_change',args=[self.older.pk]),{'title':'Not mine','text':'Cannot overwrite','_save':'Save'})
        self.older.refresh_from_db()
        self.assertEqual(self.older.title,'Alice public post')

    def test_form_exposes_content_fields_only(self):
        self.assertEqual(set(BlogPostForm().fields),{'title','text'})
