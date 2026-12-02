"""Page Object: локаторы страниц не дублируются в тестах."""
from playwright.sync_api import expect


class CatalogPage:
    def __init__(self, page, base_url):
        self.page = page
        self.url = base_url + '/catalog/'

    def open(self):
        self.page.goto(self.url, wait_until='domcontentloaded')
        expect(self.page.get_by_role('heading', name='Каталог недвижимости')).to_be_visible()

    def search(self, query):
        self.page.locator('input[name="q"]').fill(query)
        self.page.get_by_role('button', name='Применить').click()


class VacanciesPage:
    def __init__(self, page, base_url):
        self.page = page
        self.base_url = base_url

    def open(self):
        self.page.goto(self.base_url + '/vacancies/', wait_until='domcontentloaded')
        expect(self.page.get_by_role('heading', name='Вакансии')).to_be_visible()

    def apply_for(self, title):
        card = self.page.locator('.vacancy-list li').filter(has_text=title)
        card.get_by_role('link', name='Откликнуться').click()
        expect(self.page.get_by_role('heading', name='Отклик на вакансию')).to_be_visible()

    def submit_application(self, full_name, email, letter, consent=True):
        self.page.locator('input[name="full_name"]').fill(full_name)
        self.page.locator('input[name="email"]').fill(email)
        self.page.locator('textarea[name="cover_letter"]').fill(letter)
        if consent:
            self.page.locator('input[name="consent"]').check()
        self.page.get_by_role('button', name='Отправить отклик').click()


class LoginPage:
    def __init__(self, page, base_url):
        self.page = page
        self.url = base_url + '/login/'

    def login(self, username, password):
        self.page.goto(self.url)
        self.page.locator('input[name="username"]').fill(username)
        self.page.locator('input[name="password"]').fill(password)
        self.page.get_by_role('button', name='Войти').click()
