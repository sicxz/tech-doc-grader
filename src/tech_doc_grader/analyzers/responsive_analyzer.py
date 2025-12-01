"""Responsive design analyzer using Playwright for viewport testing."""

import asyncio
from pathlib import Path

from playwright.async_api import async_playwright, Page

from ..models import ResponsiveAnalysisResult


class ResponsiveAnalyzer:
    """Analyzes responsive design by testing at different viewports."""

    DESKTOP_WIDTH = 1440
    MOBILE_WIDTH = 400
    BREAKPOINT = 640

    async def analyze(self, url: str) -> ResponsiveAnalysisResult:
        """Analyze responsive design for a live URL."""
        result = ResponsiveAnalysisResult()

        async with async_playwright() as p:
            browser = await p.chromium.launch()

            try:
                # Analyze at desktop viewport
                desktop_data = await self._analyze_at_viewport(
                    browser, url, self.DESKTOP_WIDTH
                )

                # Analyze at mobile viewport
                mobile_data = await self._analyze_at_viewport(
                    browser, url, self.MOBILE_WIDTH
                )

                # Compare layouts
                result.layout_changes_detected = self._detect_layout_changes(
                    desktop_data, mobile_data
                )
                result.nav_transforms = self._detect_nav_transformation(
                    desktop_data, mobile_data
                )
                result.content_stacks = self._detect_content_stacking(
                    desktop_data, mobile_data
                )
                result.footer_stacks = self._detect_footer_stacking(
                    desktop_data, mobile_data
                )
                result.decorative_hidden_or_moved = self._detect_decorative_changes(
                    desktop_data, mobile_data
                )

                result.viewport_tests = {
                    "desktop": desktop_data,
                    "mobile": mobile_data,
                }

            finally:
                await browser.close()

        return result

    async def analyze_from_screenshots(
        self,
        desktop_screenshot: str,
        mobile_screenshot: str,
    ) -> ResponsiveAnalysisResult:
        """Analyze responsive design from pre-captured screenshots."""
        # For file-based analysis, we rely on CSS analysis
        # This is a placeholder for potential image analysis
        result = ResponsiveAnalysisResult()
        result.desktop_screenshot = desktop_screenshot
        result.mobile_screenshot = mobile_screenshot
        return result

    async def _analyze_at_viewport(
        self,
        browser,
        url: str,
        width: int,
    ) -> dict:
        """Analyze page layout at a specific viewport width."""
        context = await browser.new_context(
            viewport={"width": width, "height": 900}
        )
        page = await context.new_page()

        try:
            await page.goto(url, wait_until="networkidle", timeout=30000)

            # Get layout information
            layout_data = await page.evaluate("""
                () => {
                    const data = {
                        viewport_width: window.innerWidth,
                        nav: null,
                        main: null,
                        footer: null,
                        decorative_elements: [],
                        has_hamburger_menu: false,
                    };

                    // Check for hamburger menu indicators
                    const hamburgerSelectors = [
                        '.hamburger', '.burger', '.menu-toggle', '.nav-toggle',
                        '.mobile-menu', '.mobile-nav', '[class*="hamburger"]',
                        '[class*="burger"]', '[class*="menu-btn"]',
                        'button[aria-label*="menu"]', 'button[aria-label*="Menu"]',
                        '.fa-bars', '.menu-icon', '[class*="toggle"]'
                    ];
                    for (const selector of hamburgerSelectors) {
                        const el = document.querySelector(selector);
                        if (el) {
                            const style = window.getComputedStyle(el);
                            if (style.display !== 'none') {
                                data.has_hamburger_menu = true;
                                break;
                            }
                        }
                    }

                    // Analyze navigation
                    const nav = document.querySelector('nav');
                    if (nav) {
                        const navRect = nav.getBoundingClientRect();
                        const navStyle = window.getComputedStyle(nav);
                        data.nav = {
                            width: navRect.width,
                            height: navRect.height,
                            top: navRect.top,
                            left: navRect.left,
                            position: navStyle.position,
                            display: navStyle.display,
                            flexDirection: navStyle.flexDirection,
                        };
                    }

                    // Analyze main content
                    const main = document.querySelector('main');
                    if (main) {
                        const mainRect = main.getBoundingClientRect();
                        const mainStyle = window.getComputedStyle(main);
                        data.main = {
                            width: mainRect.width,
                            left: mainRect.left,
                            display: mainStyle.display,
                            flexDirection: mainStyle.flexDirection,
                        };
                    }

                    // Analyze footer
                    const footer = document.querySelector('footer');
                    if (footer) {
                        const footerStyle = window.getComputedStyle(footer);
                        const buttons = footer.querySelectorAll('a, button');
                        let buttonsVertical = false;

                        if (buttons.length >= 2) {
                            const rects = Array.from(buttons).map(b => b.getBoundingClientRect());
                            // Check if buttons are stacked (second button below first)
                            if (rects.length >= 2 && rects[1].top > rects[0].bottom - 5) {
                                buttonsVertical = true;
                            }
                        }

                        data.footer = {
                            display: footerStyle.display,
                            flexDirection: footerStyle.flexDirection,
                            buttonsVertical: buttonsVertical,
                        };
                    }

                    // Find elements with position: absolute
                    const allElements = document.querySelectorAll('*');
                    for (const el of allElements) {
                        const style = window.getComputedStyle(el);
                        if (style.position === 'absolute') {
                            const rect = el.getBoundingClientRect();
                            data.decorative_elements.push({
                                visible: style.display !== 'none' &&
                                         style.visibility !== 'hidden' &&
                                         style.opacity !== '0',
                                width: rect.width,
                                height: rect.height,
                            });
                        }
                    }

                    return data;
                }
            """)

            return layout_data

        finally:
            await context.close()

    def _detect_layout_changes(self, desktop: dict, mobile: dict) -> bool:
        """Detect if layout meaningfully changes between viewports."""
        if not desktop or not mobile:
            return False

        # Check if main content width changes significantly
        if desktop.get("main") and mobile.get("main"):
            desktop_main_width = desktop["main"].get("width", 0)
            mobile_main_width = mobile["main"].get("width", 0)

            # Mobile should be wider relative to viewport
            if mobile_main_width > 0:
                return True

        # Check if nav position changes
        if desktop.get("nav") and mobile.get("nav"):
            desktop_nav = desktop["nav"]
            mobile_nav = mobile["nav"]

            if desktop_nav.get("left", 0) != mobile_nav.get("left", 0):
                return True

        return False

    def _detect_nav_transformation(self, desktop: dict, mobile: dict) -> bool:
        """Detect if navigation transforms for mobile.

        Valid transformations include:
        - Sidebar to top/horizontal nav
        - Sidebar to hamburger/slide-out menu
        - Nav becoming hidden with toggle button
        - Flex direction changes
        """
        if not desktop.get("nav") or not mobile.get("nav"):
            return False

        desktop_nav = desktop["nav"]
        mobile_nav = mobile["nav"]

        # Check for hamburger menu (nav hidden or transformed)
        if mobile.get("has_hamburger_menu"):
            return True

        # Check if nav is hidden on mobile (likely hamburger menu)
        mobile_display = mobile_nav.get("display", "")
        if mobile_display == "none":
            return True

        # Check if nav moves from side to top
        desktop_at_side = desktop_nav.get("left", 0) == 0 and desktop_nav.get("width", 0) < 400
        mobile_at_top = mobile_nav.get("top", 100) < 100

        # Check if flex direction changes
        desktop_direction = desktop_nav.get("flexDirection", "")
        mobile_direction = mobile_nav.get("flexDirection", "")

        if desktop_direction != mobile_direction:
            return True

        # Check if nav width significantly changes (could indicate slide-out)
        desktop_width = desktop_nav.get("width", 0)
        mobile_width = mobile_nav.get("width", 0)
        if desktop_width > 0 and mobile_width > 0:
            # If mobile nav takes full width or is significantly different
            if mobile_width > desktop_width * 1.5 or mobile_width < desktop_width * 0.5:
                return True

        return desktop_at_side and mobile_at_top

    def _detect_content_stacking(self, desktop: dict, mobile: dict) -> bool:
        """Detect if content stacks vertically on mobile."""
        if not desktop.get("main") or not mobile.get("main"):
            return False

        # Check if flex direction changes to column
        mobile_direction = mobile["main"].get("flexDirection", "")
        return "column" in mobile_direction.lower()

    def _detect_footer_stacking(self, desktop: dict, mobile: dict) -> bool:
        """Detect if footer buttons stack vertically on mobile."""
        if not mobile.get("footer"):
            return False

        return mobile["footer"].get("buttonsVertical", False)

    def _detect_decorative_changes(self, desktop: dict, mobile: dict) -> bool:
        """Detect if decorative elements are hidden or moved on mobile."""
        desktop_decorative = desktop.get("decorative_elements", [])
        mobile_decorative = mobile.get("decorative_elements", [])

        desktop_visible = sum(1 for d in desktop_decorative if d.get("visible", False))
        mobile_visible = sum(1 for d in mobile_decorative if d.get("visible", False))

        # Elements should be hidden or reduced on mobile
        return mobile_visible < desktop_visible or mobile_visible == 0


async def analyze_responsive(url: str) -> ResponsiveAnalysisResult:
    """Convenience function to analyze responsive design."""
    analyzer = ResponsiveAnalyzer()
    return await analyzer.analyze(url)
