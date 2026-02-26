from nicegui import ui


def apply_diakonissenhaus_theme() -> None:
    """Apply a style inspired by diakonissenhaus.de."""
    ui.colors(
        primary="#0369ad",
        secondary="#5aaa28",
        accent="#ff8c00",
        dark="#212121",
        positive="#5cb85c",
        negative="#d9534f",
        warning="#f0ad4e",
        info="#319fc0",
    )

    ui.add_head_html(
        """
        <style>
            :root {
                --dk-primary: #0369ad;
                --dk-secondary: #5aaa28;
                --dk-text: #212121;
                --dk-muted: #70706f;
                --dk-border: #dedede;
                --dk-bg: #f8f8f8;
                --dk-surface: #ffffff;
            }

            /* --- Font: everything EXCEPT icons --- */
            html, body, #q-app,
            p, span, label, input, textarea, select, button, a, td, th, li,
            .q-field__native, .q-table, .q-item__label, .q-menu,
            .q-btn__content, .q-tab__label, .q-badge,
            .ag-root-wrapper {
                font-family: Verdana, Geneva, sans-serif !important;
            }

            html, body, #q-app {
                background: var(--dk-bg);
                color: var(--dk-text);
                font-size: 14px;
            }

            /* --- Typographic hierarchy --- */
            .app-title {
                font-size: 20px !important;
                font-weight: 700 !important;
                line-height: 1.3 !important;
                color: var(--dk-text);
            }

            .app-page-title {
                font-size: 22px !important;
                font-weight: 700 !important;
                line-height: 1.3 !important;
                color: var(--dk-primary);
            }

            .app-section-label {
                font-size: 13px !important;
                font-weight: 700 !important;
                text-transform: uppercase !important;
                letter-spacing: 0.04em !important;
                color: var(--dk-muted);
            }

            .app-kpi-value {
                font-size: 28px !important;
                font-weight: 700 !important;
                line-height: 1.1 !important;
            }

            /* --- Quasar overrides --- */
            .q-header {
                background: var(--dk-surface) !important;
                color: var(--dk-text) !important;
                border-bottom: 4px solid var(--dk-primary);
            }

            .q-drawer {
                background: var(--dk-surface) !important;
                border-right: 1px solid var(--dk-border);
            }

            .q-page-container, .q-page {
                background: var(--dk-bg) !important;
            }

            .q-card {
                background: var(--dk-surface) !important;
                border: 1px solid var(--dk-border) !important;
                border-radius: 0 !important;
                box-shadow: none !important;
            }

            .q-btn {
                border-radius: 0 !important;
            }

            .q-badge {
                border-radius: 0 !important;
                font-size: 12px !important;
                font-weight: 600 !important;
            }

            .q-separator {
                background: var(--dk-border) !important;
            }

            /* --- Sidebar navigation --- */
            .app-main-nav .q-btn {
                justify-content: flex-start !important;
                color: var(--dk-text) !important;
                min-height: 42px;
                font-size: 14px !important;
            }

            .app-main-nav .q-btn:hover {
                background: rgba(3, 105, 173, 0.08) !important;
            }

            .app-main-nav .nav-active {
                background: rgba(3, 105, 173, 0.14) !important;
                border-left: 4px solid var(--dk-primary);
                font-weight: 700;
            }

            .app-main-nav .nav-active .q-btn__content {
                color: var(--dk-primary) !important;
            }

            /* --- Login page --- */
            .app-login-wrap {
                min-height: 100vh;
                background: linear-gradient(180deg, #ffffff 0%, #f8f8f8 100%);
            }

            .app-login-card {
                width: min(460px, 90vw);
                padding: 12px;
            }

            /* --- AG-Grid (legacy theme classes) --- */
            .ag-theme-alpine,
            .ag-theme-balham,
            .ag-theme-quartz {
                --ag-font-family: Verdana, Geneva, sans-serif;
                --ag-font-size: 13px;
                --ag-header-background-color: #f0f3f5;
                --ag-header-foreground-color: var(--dk-text);
                --ag-border-color: var(--dk-border);
                --ag-background-color: #ffffff;
                --ag-row-hover-color: rgba(3, 105, 173, 0.05);
                --ag-selected-row-background-color: rgba(3, 105, 173, 0.10);
                --ag-header-height: 40px;
                --ag-row-height: 38px;
            }

            /* --- AG-Grid (NiceGUI 3.x, class: .nicegui-aggrid) --- */
            .nicegui-aggrid {
                --ag-font-family: Verdana, Geneva, sans-serif;
                --ag-font-size: 13px;
                --ag-foreground-color: var(--dk-text);
                --ag-data-color: var(--dk-text);
                --ag-header-foreground-color: var(--dk-text);
                --ag-header-background-color: #f0f3f5;
                --ag-border-color: var(--dk-border);
                --ag-background-color: #ffffff;
                --ag-odd-row-background-color: #ffffff;
                --ag-row-hover-color: rgba(3, 105, 173, 0.05);
                --ag-selected-row-background-color: rgba(3, 105, 173, 0.10);
                --ag-header-height: 40px;
                --ag-row-height: 38px;
            }

            .nicegui-aggrid .ag-header-cell-text,
            .nicegui-aggrid .ag-cell-value,
            .nicegui-aggrid .ag-paging-panel,
            .nicegui-aggrid .ag-floating-filter-body input,
            .nicegui-aggrid .ag-header-cell,
            .nicegui-aggrid .ag-cell {
                color: var(--dk-text) !important;
            }

            /* Hard fallback: ensure AG Grid content is actually visible */
            .nicegui-aggrid .ag-root-wrapper,
            .nicegui-aggrid .ag-root-wrapper-body,
            .nicegui-aggrid .ag-root,
            .nicegui-aggrid .ag-header,
            .nicegui-aggrid .ag-body,
            .nicegui-aggrid .ag-center-cols-container,
            .nicegui-aggrid .ag-row,
            .nicegui-aggrid .ag-cell,
            .nicegui-aggrid .ag-cell-value,
            .nicegui-aggrid .ag-header-cell,
            .nicegui-aggrid .ag-header-cell-text,
            .nicegui-aggrid .ag-floating-filter-full-body input,
            .nicegui-aggrid .ag-floating-filter-body input,
            .nicegui-aggrid .ag-paging-panel {
                color: #212121 !important;
                opacity: 1 !important;
                visibility: visible !important;
            }

            .nicegui-aggrid .ag-row {
                border-bottom: 1px solid var(--dk-border) !important;
            }

            /* --- Right drawer (detail panels) --- */
            .detail-drawer {
                background: var(--dk-surface) !important;
                border-left: 1px solid var(--dk-border) !important;
            }

            .detail-drawer .detail-title {
                font-size: 16px !important;
                font-weight: 700 !important;
                color: var(--dk-primary);
            }

            .detail-drawer .detail-label {
                font-size: 11px !important;
                font-weight: 700 !important;
                text-transform: uppercase !important;
                letter-spacing: 0.05em !important;
                color: var(--dk-muted);
            }

            .detail-drawer .detail-text {
                font-size: 14px !important;
                line-height: 1.5 !important;
                color: var(--dk-text);
            }
        </style>
        """
    )
