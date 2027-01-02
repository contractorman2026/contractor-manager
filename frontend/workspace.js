"use strict";
(() => {
    const key = 'cm-workspace-theme-v1';
    const get = () => { try {
        const v = localStorage.getItem(key);
        if (v === 'light' || v === 'dark')
            return v;
    }
    catch { } return matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'; };
    let theme = get();
    const words = { en: { menu: 'Menu', darkMode: 'Dark mode', light: 'Switch to light mode', dark: 'Switch to dark mode' }, ru: { menu: 'Меню', darkMode: 'Тёмная тема', light: 'Переключить на светлую тему', dark: 'Переключить на тёмную тему' }, es: { menu: 'Menú', darkMode: 'Modo oscuro', light: 'Cambiar al modo claro', dark: 'Cambiar al modo oscuro' } };
    const apply = () => { document.documentElement.dataset.theme = theme; try {
        localStorage.setItem(key, theme);
    }
    catch { } };
    apply();
    function start() {
        const toggle = document.createElement('button');
        toggle.id = 'workspace-theme';
        toggle.type = 'button';
        toggle.setAttribute('role', 'switch');
        toggle.innerHTML = '<span class="theme-sun" aria-hidden="true">' + navIcon('M12 3v2 M12 19v2 M3 12h2 M19 12h2 M5.6 5.6l1.4 1.4 M17 17l1.4 1.4 M18.4 5.6L17 7 M7 17l-1.4 1.4 M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z') + '</span><span class="theme-moon" aria-hidden="true">' + navIcon('M20.9 13.3A9 9 0 0 1 10.7 3.1 9 9 0 1 0 20.9 13.3z') + '</span>';
        const menu = document.createElement('button');
        menu.id = 'workspace-menu';
        menu.type = 'button';
        menu.innerHTML = navIcon('M5 7h14M5 12h14M5 17h14') + '<span></span>';
        menu.setAttribute('aria-controls', 'workspace-drawer');
        menu.setAttribute('aria-haspopup', 'dialog');
        menu.setAttribute('aria-expanded', 'false');
        const bottomNav = document.createElement('nav');
        bottomNav.id = 'workspace-bottom-nav';
        bottomNav.className = 'noprint';
        function navIcon(path) {
            return `<svg aria-hidden="true" viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${path}"></path></svg>`;
        }
        const destinations = [
            { page: 'Dashboard', icon: 'M4 4h7v7H4z M15 4h5v7h-5z M4 15h7v5H4z M15 15h5v5h-5z' },
            { page: 'Clients', icon: 'M4 20v-2a4 4 0 0 1 4-4h4a4 4 0 0 1 4 4v2 M14 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0 M17 5a3 3 0 0 1 0 6 M18 15a3 3 0 0 1 2 3v2' },
            {page:'Projects',icon:'M3 7V5a2 2 0 0 1 2-2h5l2 3h7a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7z M3 10h18'},
            { page: 'Create', icon: 'M5 12h14 M12 5v14' },
            {page:'Expenses',icon:'M5 21V3l3 2 4-2 4 2 3-2v18l-3-2-4 2-4-2-3 2z M9 10h6 M9 14h4'},
            { page: 'Calendar', icon: 'M5 5h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2z M7 3v4 M17 3v4 M3 10h18 M8 15h2 M14 15h2' }
        ].map(({ page, icon }) => {
            const button = document.createElement('button');
            button.type = 'button';
            button.dataset.destination = page;
            button.innerHTML = navIcon(icon) + '<span></span>';
            bottomNav.append(button);
            return { page, button };
        });
        bottomNav.append(menu);
        const aside = document.querySelector('aside');
        const nav = document.querySelector('nav');
        const preferences = document.querySelector('.workspace-preferences');
        const host = preferences || document.createElement('div');
        if (!preferences)
            host.className = 'workspace-tools noprint';
        host.insertBefore(toggle, host.querySelector('#companyQuickSwitch'));
        const drawer = document.createElement('dialog');
        drawer.id = 'workspace-drawer';
        const close = document.createElement('button');
        close.type = 'button';
        close.className = 'workspace-menu-close secondary';
        close.innerHTML = '<span aria-hidden="true">×</span>';
        drawer.append(close);
        if (aside && nav) {
            aside.before(bottomNav);
            const findDestination = (page) => nav.querySelector(`[data-workspace-page="${page}"]`);
            function syncDestinations() {
                for (const { page, button } of destinations) {
                    if(page==='Create'){
                     button.querySelector('span').textContent=document.documentElement.lang==='ru'?'Создать':document.documentElement.lang==='es'?'Crear':'Create';
                     button.setAttribute('aria-haspopup','dialog');
                     continue;
                    }
                    const original = findDestination(page);
                    const label=original?.textContent||page;
                    button.setAttribute('aria-label',label);
                    button.querySelector('span').textContent=page==='Dashboard'&&document.documentElement.lang==='en'?'Home':label;
                    if (original?.classList.contains('active'))
                        button.setAttribute('aria-current', 'page');
                    else
                        button.removeAttribute('aria-current');
                }
            }
            for (const { page, button } of destinations) {
                button.addEventListener('click', () => {
                    if(page==='Create'){window.dispatchEvent(new Event('workspace-create'));return;}
                    const original = findDestination(page);
                    if (!original)
                        return;
                    original.click();
                    syncDestinations();
                    window.scrollTo(0, 0);
                });
            }
            syncDestinations();
            new MutationObserver(syncDestinations).observe(nav, { childList: true });
            if (!preferences)
                aside.append(host);
            document.body.append(drawer);
            menu.addEventListener('click', () => {
                drawer.append(aside);
                drawer.showModal();
                menu.setAttribute('aria-expanded', 'true');
                close.focus();
            });
            close.addEventListener('click', () => drawer.close());
            drawer.addEventListener('click', event => {
                if (event.target !== drawer)
                    return;
                const bounds = drawer.getBoundingClientRect();
                if (event.clientX < bounds.left || event.clientX > bounds.right ||
                    event.clientY < bounds.top || event.clientY > bounds.bottom)
                    drawer.close();
            });
            drawer.addEventListener('close', () => {
                bottomNav.after(aside);
                menu.setAttribute('aria-expanded', 'false');
                menu.focus({ preventScroll: true });
            });
            nav.addEventListener('click', event => {
                if (drawer.open && event.target.closest('button')) {
                    drawer.close();
                    window.scrollTo(0, 0);
                }
            });
            matchMedia('(max-width: 750px), (max-width: 900px) and (pointer: coarse)')
                .addEventListener('change', event => { if (!event.matches && drawer.open)
                drawer.close(); });
        }
        else {
            document.body.append(host);
            host.classList.add('standalone-tools');
        }
        function labels() {
            const lang = document.documentElement.lang;
            const w = words[lang] || words.en;
            const mobileWords = ({ en: ['More', 'Main navigation'], ru: ['Ещё', 'Основная навигация'], es: ['Más', 'Navegación principal'] })[lang] || ['More', 'Main navigation'];
            menu.querySelector('span').textContent = mobileWords[0];
            bottomNav.setAttribute('aria-label', mobileWords[1]);
            drawer.setAttribute('aria-label', w.menu);
            close.setAttribute('aria-label', ({ en: 'Close menu', ru: 'Закрыть меню', es: 'Cerrar menú' })[lang] || 'Close menu');
            toggle.setAttribute('aria-label', w.darkMode);
            toggle.setAttribute('aria-checked', String(theme === 'dark'));
            toggle.title = w[theme === 'dark' ? 'light' : 'dark'];
        }
        labels();
        new MutationObserver(labels).observe(document.documentElement, { attributes: true, attributeFilter: ['lang'] });
        toggle.addEventListener('click', () => { theme = theme === 'dark' ? 'light' : 'dark'; apply(); labels(); });
    }
    if (document.readyState === 'loading')
        document.addEventListener('DOMContentLoaded', start);
    else
        start();
})();
