from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.messages import ERROR, get_messages
from django.shortcuts import resolve_url
from django.test import Client, TestCase
from django.urls import reverse

from apps.accounts.models import CustomUser

STUDENT_ROUTES = (
    'enrollment:select_courses',
    'enrollment:schedule',
    'academics:transcript',
    'finance:wallet',
    'advisor:home',
)
PROFESSOR_ROUTES = ('professor:my_courses',)
REGISTRAR_ROUTES = ('management:registrar_desk',)
DEPARTMENT_ROUTES = ('management:department_dashboard',)
MANAGEMENT_ROUTES = REGISTRAR_ROUTES + DEPARTMENT_ROUTES
ALL_ROUTES = STUDENT_ROUTES + PROFESSOR_ROUTES + MANAGEMENT_ROUTES

ALLOWED_ROUTES = {
    'student': STUDENT_ROUTES,
    'professor': PROFESSOR_ROUTES,
    'registrar': REGISTRAR_ROUTES,
    'department_head': DEPARTMENT_ROUTES + REGISTRAR_ROUTES + PROFESSOR_ROUTES,
}

DENIED_MESSAGES = {
    'management:registrar_desk': 'شما مجوز دسترسی به میز کار آموزش را ندارید.',
    'management:department_dashboard': 'شما مجوز دسترسی به پنل مدیرگروه را ندارید.',
    'professor:my_courses': 'شما مجوز دسترسی به پنل اساتید را ندارید.',
}

ROLE_HOMES = {
    'student': 'home',
    'professor': 'professor:my_courses',
    'registrar': 'management:registrar_desk',
    'department_head': 'management:department_dashboard',
}

ADMIN_LINKS = DEPARTMENT_ROUTES + REGISTRAR_ROUTES + PROFESSOR_ROUTES
SIDEBAR_LINKS = {
    'student': STUDENT_ROUTES,
    'professor': PROFESSOR_ROUTES,
    'registrar': REGISTRAR_ROUTES,
    'department_head': ADMIN_LINKS,
    'superuser': ADMIN_LINKS,
}
BOTTOM_NAV_LINKS = {
    'student': ('enrollment:select_courses', 'enrollment:schedule', 'advisor:home'),
    'professor': PROFESSOR_ROUTES,
    'registrar': REGISTRAR_ROUTES,
    'department_head': DEPARTMENT_ROUTES + REGISTRAR_ROUTES,
    'superuser': DEPARTMENT_ROUTES + REGISTRAR_ROUTES,
}


def visit(user, route_name):
    client = Client()
    if user is not None:
        client.force_login(user)
    return client.get(reverse(route_name))


def error_messages(response):
    """پیام‌های خطای ثبت‌شده در همان درخواست."""
    return [str(m) for m in get_messages(response.wsgi_request) if m.level == ERROR]


def expected_redirects(role, route_name):
    home = reverse('home')
    professor_home = reverse('professor:my_courses')

    if route_name in MANAGEMENT_ROUTES:
        return {professor_home} if role == 'professor' else {home}
    if route_name in PROFESSOR_ROUTES:
        return {home}
    return {home, reverse(ROLE_HOMES[role])}


def html_section(html, start_marker, end_marker):
    start = html.index(start_marker)
    end = html.index(end_marker, start)
    return html[start:end]


class RoleGuardTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        password = 'Guard-Test-123'
        cls.users = {
            role: CustomUser.objects.create_user(
                username=f'{role}_guard', password=password, role=role,
            )
            for role in ALLOWED_ROUTES
        }

        cls.superusers = {
            'student': CustomUser.objects.create_superuser(
                username='root_student_role', email='root1@example.com', password=password,
            ),
            'professor': CustomUser.objects.create_superuser(
                username='root_professor_role', email='root2@example.com', password=password,
                role='professor',
            ),
        }

    def test_anonymous_user_is_redirected_to_login(self):
        login_path = resolve_url(settings.LOGIN_URL)
        for route in ALL_ROUTES:
            with self.subTest(route=route):
                response = visit(None, route)
                self.assertEqual(response.status_code, 302)
                self.assertEqual(urlsplit(response.url).path, login_path)

    def test_allowed_routes_return_200(self):
        for role, user in self.users.items():
            for route in ALLOWED_ROUTES[role]:
                with self.subTest(role=role, route=route):
                    response = visit(user, route)
                    self.assertEqual(response.status_code, 200)

    def test_forbidden_routes_redirect_with_error_message(self):
        for role, user in self.users.items():
            forbidden = [route for route in ALL_ROUTES if route not in ALLOWED_ROUTES[role]]
            for route in forbidden:
                with self.subTest(role=role, route=route):
                    response = visit(user, route)
                    self.assertEqual(response.status_code, 302)
                    self.assertIn(urlsplit(response.url).path, expected_redirects(role, route))

                    errors = error_messages(response)
                    self.assertTrue(errors, 'پیام خطای دسترسی ثبت نشده است.')
                    expected_text = DENIED_MESSAGES.get(route)
                    if expected_text:
                        self.assertIn(expected_text, errors)

    def test_superuser_can_access_management_routes(self):
        routes = MANAGEMENT_ROUTES + PROFESSOR_ROUTES
        for label, user in self.superusers.items():
            for route in routes:
                with self.subTest(superuser_role=label, route=route):
                    response = visit(user, route)
                    self.assertEqual(response.status_code, 200)
                    self.assertFalse(error_messages(response))

    def test_denied_message_is_shown_once_after_redirect(self):
        message = DENIED_MESSAGES['management:registrar_desk']
        client = Client()
        client.force_login(self.users['professor'])

        response = client.get(reverse('management:registrar_desk'), follow=True)
        final_path = urlsplit(response.redirect_chain[-1][0]).path
        self.assertEqual(final_path, reverse('professor:my_courses'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, message)

        refreshed = client.get(reverse('professor:my_courses'))
        self.assertNotContains(refreshed, message)

    def test_sidebar_and_bottom_nav_match_role(self):
        viewers = dict(self.users)
        viewers['superuser'] = self.superusers['student']

        for key, user in viewers.items():
            with self.subTest(user=key):
                response = visit(user, 'accounts:profile')
                self.assertEqual(response.status_code, 200)
                html = response.content.decode()

                sidebar = html_section(html, '<aside class="portal-sidebar"', '</aside>')
                bottom_nav = html_section(html, '<nav class="mobile-bottom-nav', '</nav>')

                sections = (
                    ('سایدبار', sidebar, SIDEBAR_LINKS[key]),
                    ('نوار پایین موبایل', bottom_nav, BOTTOM_NAV_LINKS[key]),
                )
                for section_name, section, expected_links in sections:
                    for route in ALL_ROUTES:
                        shown = f'href="{reverse(route)}"' in section
                        self.assertEqual(
                            shown, route in expected_links,
                            f'{section_name}: لینک {route} برای نقش {key} باید '
                            f'{"نمایش داده شود" if route in expected_links else "نمایش داده نشود"}.',
                        )
                    for fixed_route in ('home', 'accounts:profile'):
                        self.assertIn(f'href="{reverse(fixed_route)}"', section)

                self.assertIn(f'href="{reverse("accounts:logout")}"', sidebar)
