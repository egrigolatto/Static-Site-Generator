import asyncio
import os
import shutil
import tempfile
import unittest

from static_site_generator.project import (
    create_project,
    recent_projects,
    remember_project,
)
from static_site_generator.tui import (
    MenuScreen,
    NewProjectScreen,
    ProjectScreen,
    PromptModal,
    RecentScreen,
    SiteApp,
)


class RecentFilesMixin:
    def isolate_recent(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        path = os.path.join(tmp, "recent.json")
        old = os.environ.get("SSG_RECENT_FILE")
        os.environ["SSG_RECENT_FILE"] = path

        def restore():
            if old is None:
                os.environ.pop("SSG_RECENT_FILE", None)
            else:
                os.environ["SSG_RECENT_FILE"] = old

        self.addCleanup(restore)
        return tmp


class TestRecentProjects(unittest.TestCase, RecentFilesMixin):
    def test_empty(self):
        self.isolate_recent()
        self.assertEqual(recent_projects(), [])

    def test_mru_cap_and_dedup(self):
        tmp = self.isolate_recent()
        roots = []
        for i in range(12):
            root = create_project(os.path.join(tmp, f"p{i}"))
            roots.append(root)
            remember_project(root)
        recents = recent_projects()
        self.assertEqual(len(recents), 10)
        self.assertEqual(recents[0], os.path.realpath(roots[-1]))
        # re-recordar uno existente lo sube al tope sin duplicar
        remember_project(roots[3])
        recents = recent_projects()
        self.assertEqual(recents[0], os.path.realpath(roots[3]))
        self.assertEqual(len(recents), 10)

    def test_deleted_projects_are_dropped(self):
        tmp = self.isolate_recent()
        root = create_project(os.path.join(tmp, "p"))
        remember_project(root)
        shutil.rmtree(root)
        self.assertEqual(recent_projects(), [])


class TestTuiFlows(unittest.TestCase, RecentFilesMixin):
    """Smoke tests headless de la app (textual run_test)."""

    def test_menu_renders(self):
        self.isolate_recent()

        async def scenario():
            app = SiteApp()
            async with app.run_test() as pilot:
                await pilot.pause(0.2)
                assert isinstance(app.screen, MenuScreen)
                assert app.screen.query_one("#new") is not None
                assert app.screen.query_one("#quit") is not None

        asyncio.run(scenario())

    def test_wizard_creates_project_and_dashboard(self):
        tmp = self.isolate_recent()
        dest = os.path.join(tmp, "blog-tui")

        async def scenario():
            app = SiteApp()
            async with app.run_test() as pilot:
                await pilot.pause()
                app.push_screen(NewProjectScreen())
                await pilot.pause()
                screen = app.screen
                screen.query_one("#inp-path").value = dest
                screen.query_one("#inp-title").value = "Blog TUI"
                screen.query_one("#create").press()
                await pilot.pause(0.3)
                assert isinstance(app.screen, ProjectScreen), type(app.screen)
                assert os.path.isfile(os.path.join(dest, "site.yaml"))
                # build desde el dashboard
                app.screen.query_one("#build").press()
                await pilot.pause(0.5)
                assert os.path.isfile(os.path.join(dest, "site", "index.html"))
                # nuevo post vía modal
                app.screen.query_one("#post").press()
                await pilot.pause()
                assert isinstance(app.screen, PromptModal)
                app.screen.query_one("#prompt-input").value = "Post por TUI"
                app.screen.query_one("#prompt-ok").press()
                await pilot.pause(0.3)
                assert os.path.isfile(
                    os.path.join(dest, "content", "blog", "post-por-tui", "index.md")
                )

        asyncio.run(scenario())

    def test_recent_list_finds_created_project(self):
        tmp = self.isolate_recent()
        root = create_project(os.path.join(tmp, "ya-visitado"))
        remember_project(root)
        self.assertEqual(recent_projects()[0], os.path.realpath(root))

    def test_recent_flow_regression(self):
        """Bug reportado por el usuario: 'Abrir reciente' crasheaba porque el
        id del Button llevaba la ruta (caracteres inválidos para textual)."""
        tmp = self.isolate_recent()
        root = create_project(os.path.join(tmp, "visitado"))
        remember_project(root)

        async def scenario():
            app = SiteApp()
            async with app.run_test() as pilot:
                await pilot.pause(0.2)
                app.screen.query_one("#recent").press()
                await pilot.pause(0.3)
                assert isinstance(app.screen, RecentScreen)
                app.screen.query_one("#recent-0").press()
                await pilot.pause(0.4)
                assert isinstance(app.screen, ProjectScreen), type(app.screen)

        asyncio.run(scenario())


if __name__ == "__main__":
    unittest.main()
