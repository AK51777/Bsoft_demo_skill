(function () {
  "use strict";

  let dialogCount = 0;
  let filterCount = 0;
  let shellCount = 0;

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
  }

  function appendValue(container, value) {
    if (value instanceof Node) {
      container.append(value);
    } else if (value != null) {
      container.append(String(value));
    }
  }

  function spinner() {
    const node = element("span", "bf-spinner");
    node.setAttribute("aria-hidden", "true");
    return node;
  }

  function createShell({
    systemName, layout = "side", items = [], current, breadcrumbs = [],
    context, operator, onNavigate, footer, workspaceTabs,
    collapsible = layout === "side" && items.length > 0
  } = {}) {
    const root = element("div", "bf-shell bf-shell--" + layout);
    const name = element("div", "bf-system-name", systemName);
    const column = element("div", "bf-shell-column");
    const header = element("header", "bf-topbar");
    const contextNode = element("span", "bf-shell-context", context);
    const operatorNode = element("span", "bf-shell-operator");
    const menu = element("nav", "bf-nav");
    menu.setAttribute("aria-label", "业务导航");
    const shellId = ++shellCount;
    const canCollapse = layout === "side" && collapsible;
    const navigate = workspaceTabs ? (key) => tabs.open(key) : onNavigate;

    const links = items.map((item) => {
      const tag = item.href ? "a" : navigate ? "button" : "span";
      const link = element(tag, "bf-nav-item");
      if (tag === "a") link.href = item.href;
      if (tag === "button") {
        link.type = "button";
        link.addEventListener("click", () => navigate(item.key));
      }
      if (item.icon || canCollapse) {
        const icon = element("span", "bf-nav-icon", item.icon || "▤");
        if (!item.icon) icon.classList.add("bf-nav-icon--fallback");
        icon.setAttribute("aria-hidden", "true");
        link.append(icon);
      }
      const label = element("span", "bf-nav-label", item.label);
      link.append(label);
      if (canCollapse) {
        const hint = element("span", "bf-nav-hint", item.label);
        hint.setAttribute("aria-hidden", "true");
        link.append(hint);
      }
      menu.append(link);
      return [item.key, link];
    });

    if (layout === "side") {
      const sidebar = element("aside", "bf-sidebar");
      sidebar.append(name, menu);
      root.append(sidebar);
      if (canCollapse) {
        sidebar.id = "bf-sidebar-" + shellId;
        const toggle = createButton({label: "收起菜单", variant: "icon", icon: "☰"});
        toggle.classList.add("bf-sidebar-toggle");
        toggle.setAttribute("aria-controls", sidebar.id);
        function setCollapsed(collapsed) {
          const label = collapsed ? "展开菜单" : "收起菜单";
          root.classList.toggle("bf-shell--collapsed", collapsed);
          toggle.setAttribute("aria-expanded", String(!collapsed));
          toggle.setAttribute("aria-label", label);
          toggle.title = label;
        }
        toggle.addEventListener("click", () => setCollapsed(toggle.getAttribute("aria-expanded") === "true"));
        setCollapsed(false);
        header.append(toggle);
      }
    } else {
      header.append(name, menu);
    }
    menu.hidden = !links.length;

    const workspace = element("main", "bf-workspace");
    const trail = element("nav", "bf-breadcrumb");
    trail.setAttribute("aria-label", "当前位置");
    const trailList = element("ol");
    trail.append(trailList);
    const content = element("div", "bf-shell-content");
    const tabs = workspaceTabs && createWorkspaceTabs({
      ...workspaceTabs, shellId, items, content,
      onChange(key) {
        update({current: key});
        workspaceTabs.onChange?.(key);
      },
      returnToMenu: (key) => links.find(([itemKey]) => itemKey === key)?.[1].focus()
    });
    header.append(tabs ? tabs.element : contextNode, operatorNode);
    workspace.append(trail, content);
    column.append(header, workspace);
    if (footer != null) {
      const bottom = element("footer", "bf-shell-footer");
      appendValue(bottom, footer);
      column.append(bottom);
    }
    root.append(column);

    function update(next = {}) {
      if ("current" in next) current = next.current;
      if ("breadcrumbs" in next) breadcrumbs = next.breadcrumbs;
      if ("operator" in next) operator = next.operator;
      for (const [key, link] of links) {
        if (key === current) link.setAttribute("aria-current", "page");
        else link.removeAttribute("aria-current");
      }
      trailList.replaceChildren(...breadcrumbs.map((entry, index) => {
        const crumb = typeof entry === "string" ? {label: entry} : entry;
        const item = element("li");
        const isCurrent = index === breadcrumbs.length - 1;
        if (isCurrent) item.setAttribute("aria-current", "page");
        if (crumb.href && !isCurrent) {
          const anchor = element("a", "", crumb.label);
          anchor.href = crumb.href;
          item.append(anchor);
        } else {
          item.textContent = crumb.label;
        }
        return item;
      }));
      trail.hidden = !breadcrumbs.length;
      operatorNode.replaceChildren();
      appendValue(operatorNode, operator);
    }

    update();
    return {element: root, content, update, ...(tabs && {openPage: tabs.open})};
  }

  function createWorkspaceTabs({shellId, items, content, renderPage, onChange, returnToMenu}) {
    const strip = element("div", "bf-workspace-tabs");
    strip.setAttribute("role", "tablist");
    strip.setAttribute("aria-label", "工作页签");
    strip.hidden = true;
    const empty = element("p", "bf-workspace-empty", "请从业务菜单打开页面。");
    content.append(empty);
    const pages = new Map();
    let activeKey;
    let nextId = 0;

    function showTab(tab) {
      const bounds = tab.parentElement.getBoundingClientRect();
      const viewport = strip.getBoundingClientRect();
      if (bounds.left < viewport.left) strip.scrollLeft += bounds.left - viewport.left;
      if (bounds.right > viewport.right) strip.scrollLeft += bounds.right - viewport.right;
    }

    function activate(key) {
      if (activeKey !== key) {
        activeKey = key;
        for (const [pageKey, {tab, panel}] of pages) {
          const selected = pageKey === key;
          tab.setAttribute("aria-selected", String(selected));
          tab.tabIndex = selected ? 0 : -1;
          panel.hidden = !selected;
        }
        onChange(key);
      }
      const active = pages.get(key);
      if (active) showTab(active.tab);
    }

    function close(key) {
      const keys = [...pages.keys()];
      const index = keys.indexOf(key);
      const {tab, panel} = pages.get(key);
      const restoreFocus = tab.parentElement.contains(document.activeElement);
      panel.remove();
      tab.parentElement.remove();
      pages.delete(key);
      empty.hidden = pages.size > 0;
      strip.hidden = !pages.size;
      if (activeKey === key) activate(keys[index + 1] ?? keys[index - 1]);
      else activate(activeKey);
      if (restoreFocus) {
        const active = pages.get(activeKey);
        if (active) active.tab.focus({preventScroll: true});
        else returnToMenu(key);
      }
    }

    function open(key) {
      const item = items.find((entry) => entry.key === key && !entry.href);
      if (!item) return;
      if (!pages.has(key)) {
        const panel = element("section", "bf-workspace-panel");
        const tab = element("button", "bf-workspace-tab", item.label);
        const id = "bf-workspace-" + shellId + "-" + (++nextId);
        tab.id = id + "-tab";
        tab.type = "button";
        tab.setAttribute("role", "tab");
        tab.setAttribute("aria-controls", id);
        tab.addEventListener("click", () => activate(key));
        panel.id = id;
        panel.setAttribute("role", "tabpanel");
        panel.setAttribute("aria-labelledby", tab.id);
        const closeButton = createButton({
          label: "关闭" + item.label + "页签", variant: "icon", icon: "×", onClick: () => close(key)
        });
        closeButton.classList.add("bf-workspace-tab-close");
        const group = element("div", "bf-workspace-tab-group");
        group.setAttribute("role", "presentation");
        group.append(tab, closeButton);
        renderPage(key, panel);
        content.append(panel);
        strip.append(group);
        pages.set(key, {tab, panel});
        empty.hidden = true;
        strip.hidden = false;
      }
      activate(key);
    }

    strip.addEventListener("keydown", (event) => {
      const keys = [...pages.keys()];
      const index = keys.indexOf(activeKey);
      if (event.target !== pages.get(activeKey)?.tab) return;
      const targets = {
        ArrowLeft: keys.at(index - 1), ArrowRight: keys[(index + 1) % keys.length],
        Home: keys[0], End: keys.at(-1)
      };
      if (!(event.key in targets)) return;
      event.preventDefault();
      const key = targets[event.key];
      activate(key);
      pages.get(key).tab.focus({preventScroll: true});
    });
    return {element: strip, open};
  }

  function setButtonState(button, options = {}) {
    const {
      disabled = button.dataset.disabled === "true",
      loading = button.dataset.loading === "true"
    } = options;
    button.dataset.disabled = String(disabled);
    button.dataset.loading = String(loading);
    button.disabled = disabled || loading;
    if (loading) button.setAttribute("aria-busy", "true");
    else button.removeAttribute("aria-busy");
  }

  function createButton({
    label, variant = "primary", tone = "theme", size = "md", shape = "rounded",
    type = "button", disabled = false, loading = false, icon, iconOnly = variant === "icon",
    onClick, ariaLabel
  }) {
    const button = element("button", "bf-button bf-button--" + variant + " bf-size-" + size);
    button.type = type;
    button.dataset.shape = shape;
    button.dataset.tone = tone;
    button.dataset.iconOnly = String(iconOnly);
    if (ariaLabel || iconOnly) button.setAttribute("aria-label", ariaLabel ?? label);
    if (icon != null) {
      const iconNode = element("span", "bf-button-icon");
      iconNode.setAttribute("aria-hidden", "true");
      appendValue(iconNode, icon);
      button.append(iconNode);
    }
    if (!iconOnly) button.append(element("span", "bf-button-caption", label));
    button.append(spinner());
    if (onClick) button.addEventListener("click", onClick);
    setButtonState(button, {disabled, loading});
    return button;
  }

  function createFilterBar({
    fields, values = {}, size = "md", submitLabel = "查询", resetLabel = "重置",
    onSubmit, onReset = onSubmit
  }) {
    const form = element("form", "bf-filter bf-size-" + size);
    form.setAttribute("aria-label", "筛选条件");
    const initial = {};
    const controls = new Map();
    const instance = ++filterCount;
    for (const [index, field] of fields.entries()) {
      const wrapper = element("div", "bf-field");
      const label = element("label", "bf-field-label", field.label);
      const control = element(field.type === "select" ? "select" : "input", "bf-control");
      control.id = "bf-filter-" + instance + "-" + index;
      label.htmlFor = control.id;
      control.name = field.name;
      control.disabled = Boolean(field.disabled);
      control.required = Boolean(field.required);
      label.dataset.required = String(control.required);
      if (field.width) control.style.setProperty("--bf-field-width", field.width);
      if (field.type === "select") {
        for (const item of field.options ?? []) {
          const option = new Option(item.label, item.value);
          option.disabled = Boolean(item.disabled);
          control.add(option);
        }
      } else {
        control.type = field.type ?? "text";
        control.placeholder = field.placeholder ?? "";
        for (const key of ["min", "max", "step", "maxLength"]) {
          if (field[key] != null) control[key] = field[key];
        }
      }
      control.value = values[field.name] ?? field.value ?? control.value;
      initial[field.name] = control.value;
      controls.set(field.name, control);
      wrapper.append(label, control);
      form.append(wrapper);
    }

    function getValues() {
      return Object.fromEntries([...controls].map(([key, control]) => [key, control.value]));
    }

    function setValues(patch) {
      for (const [name, value] of Object.entries(patch)) {
        const control = controls.get(name);
        if (control) control.value = value ?? "";
      }
    }

    const actions = element("div", "bf-filter-actions");
    actions.append(
      createButton({label: submitLabel, type: "submit", variant: "outline", size}),
      createButton({label: resetLabel, type: "reset", variant: "secondary", size})
    );
    form.append(actions);
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      onSubmit?.(getValues());
    });
    form.addEventListener("reset", (event) => {
      event.preventDefault();
      setValues(initial);
      onReset?.(getValues());
    });

    return {element: form, getValues, setValues};
  }

  function createTable({
    label = "业务列表", columns, size = "md", striped = false, bordered = false,
    getRowKey = (row) => row.id, onDetail, detailLabel = "查看", emptyText = "暂无数据"
  }) {
    const wrap = element("div", "bf-table-wrap");
    const table = element("table", "bf-table bf-table--" + size);
    table.classList.toggle("bf-table--striped", striped);
    table.classList.toggle("bf-table--bordered", bordered);
    table.setAttribute("aria-label", label);
    if (size === "sm") wrap.style.setProperty("--bf-table-row-height", "var(--bf-size-9)");

    const colgroup = element("colgroup");
    const header = table.createTHead().insertRow();
    for (const column of columns) {
      const col = element("col");
      if (column.width) col.style.width = column.width;
      colgroup.append(col);
      const cell = element("th", "", column.label);
      cell.scope = "col";
      cell.dataset.align = column.align ?? "left";
      header.append(cell);
    }
    if (onDetail) {
      const col = element("col");
      col.style.width = "80px";
      colgroup.append(col);
      const cell = element("th", "bf-table-action", "操作");
      cell.scope = "col";
      header.append(cell);
    }
    table.prepend(colgroup);

    const body = table.createTBody();
    const busy = element("div", "bf-table-progress");
    busy.setAttribute("role", "status");
    busy.append(spinner(), document.createTextNode("加载中"));
    busy.hidden = true;
    wrap.append(table, busy);

    function render(rows, {loading = false, selectedKey, highlightedKeys = []} = {}) {
      table.setAttribute("aria-busy", String(loading));
      busy.hidden = !loading;
      body.inert = loading;
      const output = document.createDocumentFragment();
      const highlighted = new Set(highlightedKeys.map(String));
      if (!rows.length) {
        const row = element("tr");
        const cell = element("td", "bf-table-empty", loading ? "" : emptyText);
        cell.colSpan = columns.length + Number(Boolean(onDetail));
        row.append(cell);
        output.append(row);
      }
      for (const [index, record] of rows.entries()) {
        const key = String(getRowKey(record));
        const row = element("tr");
        row.dataset.rowKey = key;
        row.dataset.selected = String(selectedKey != null && String(selectedKey) === key);
        row.dataset.highlighted = String(highlighted.has(key));
        for (const column of columns) {
          const cell = element("td");
          cell.dataset.align = column.align ?? "left";
          const value = record[column.key];
          appendValue(cell, column.render ? column.render(value, record, index) : value ?? "—");
          row.append(cell);
        }
        if (onDetail) {
          const cell = element("td", "bf-table-action");
          const button = createButton({label: detailLabel, ariaLabel: detailLabel + " " + key, variant: "text", size: "xs"});
          button.addEventListener("click", () => onDetail(record, button));
          cell.append(button);
          row.append(cell);
        }
        output.append(row);
      }
      body.replaceChildren(output);
    }

    render([]);
    return {element: wrap, render};
  }

  function pageItems(page, last) {
    if (last <= 7) return Array.from({length: last}, (_, index) => index + 1);
    const start = Math.min(Math.max(2, page - 2), last - 5);
    const items = [1];
    if (start > 2) items.push("…");
    for (let number = start; number < start + 5; number++) items.push(number);
    if (start + 5 < last) items.push("…");
    items.push(last);
    return items;
  }

  function createPagination({
    pageSizes = [10, 20, 50], showTotal = true, allowJump = false, onChange
  } = {}) {
    const nav = element("nav", "bf-pagination");
    nav.setAttribute("aria-label", "分页");
    const totalText = element("span", "bf-pagination-total");
    totalText.setAttribute("aria-live", "polite");
    const items = element("div", "bf-page-items");
    const pageSizeSelect = element("select", "bf-control");
    pageSizeSelect.setAttribute("aria-label", "每页条数");
    pageSizeSelect.dataset.pageFocus = "size";
    const jump = element("form", "bf-page-jump");
    const jumpInput = element("input", "bf-control");
    jumpInput.type = "number";
    jumpInput.min = "1";
    jumpInput.step = "1";
    jumpInput.required = true;
    jumpInput.setAttribute("aria-label", "跳至页码");
    jumpInput.dataset.pageFocus = "jump";
    jump.append("跳至", jumpInput, "页");
    if (showTotal) nav.append(totalText);
    nav.append(items);
    if (allowJump) nav.append(jump);
    if (pageSizes.length) nav.append(pageSizeSelect);

    let currentPage;
    let currentSize;
    let lastPage;
    let blocked;

    function change(page, pageSize) {
      if (blocked || (page === currentPage && pageSize === currentSize)) return;
      onChange?.({page, pageSize});
    }

    function pageButton(key, text, name, target, disabled) {
      const button = element("button", "bf-page-button", text);
      button.type = "button";
      button.dataset.pageFocus = String(key);
      button.setAttribute("aria-label", name);
      button.disabled = disabled;
      button.addEventListener("click", () => change(target, currentSize));
      return button;
    }

    function render({page = 1, pageSize = pageSizes[0] ?? 10, total = 0, disabled = false} = {}) {
      const focused = nav.contains(document.activeElement) ? document.activeElement.dataset.pageFocus : undefined;
      currentSize = Math.max(1, Math.trunc(pageSize) || 1);
      total = Math.max(0, Math.trunc(total) || 0);
      lastPage = Math.max(1, Math.ceil(total / currentSize));
      currentPage = Math.min(lastPage, Math.max(1, Math.trunc(page) || 1));
      blocked = disabled || total === 0;
      const totalLabel = "共 " + total + " 条数据";
      if (totalText.textContent !== totalLabel) totalText.textContent = totalLabel;

      const previous = pageButton("previous", "‹", "上一页", currentPage - 1, blocked || currentPage === 1);
      const next = pageButton("next", "›", "下一页", currentPage + 1, blocked || currentPage === lastPage);
      previous.classList.add("bf-page-arrow");
      next.classList.add("bf-page-arrow");
      const buttons = pageItems(currentPage, lastPage).map((number) => {
        if (number === "…") return element("span", "bf-page-gap", number);
        const button = pageButton(number, number, "第 " + number + " 页", number, blocked);
        if (number === currentPage) button.setAttribute("aria-current", "page");
        return button;
      });
      items.replaceChildren(previous, ...buttons, next);

      pageSizeSelect.disabled = blocked;
      if (pageSizes.length) {
        const sizes = [...new Set([...pageSizes, currentSize])].sort((a, b) => a - b);
        pageSizeSelect.replaceChildren(...sizes.map((size) => new Option(size + " 条/页", size)));
        pageSizeSelect.value = String(currentSize);
      }
      jumpInput.disabled = blocked;
      jumpInput.max = String(lastPage);
      jumpInput.value = "";

      if (focused && !nav.contains(document.activeElement)) {
        const target = [...nav.querySelectorAll("[data-page-focus]")]
          .find((item) => item.dataset.pageFocus === focused && !item.disabled);
        (target ?? nav.querySelector('[aria-current="page"]:not(:disabled)'))?.focus();
      }
    }

    pageSizeSelect.addEventListener("change", () => change(1, Number(pageSizeSelect.value)));
    jump.addEventListener("submit", (event) => {
      event.preventDefault();
      const target = jumpInput.valueAsNumber;
      if (Number.isInteger(target) && target >= 1 && target <= lastPage) change(target, currentSize);
    });

    render();
    return {element: nav, render};
  }

  function createDetailDialog({width = 640, beforeClose} = {}) {
    const dialog = element("dialog", "bf-dialog");
    dialog.style.setProperty("--bf-dialog-width", width + "px");
    const header = element("header", "bf-dialog-header");
    const titleNode = element("h2", "bf-dialog-title");
    titleNode.id = "bf-dialog-title-" + ++dialogCount;
    dialog.setAttribute("aria-labelledby", titleNode.id);
    const closeButton = createButton({
      label: "关闭弹窗", icon: element("span", "bf-dialog-close-mark"),
      variant: "icon", size: "xs", onClick: close
    });
    closeButton.autofocus = true;
    header.append(titleNode, closeButton);
    const body = element("div", "bf-dialog-body");
    const footer = element("footer", "bf-dialog-footer");
    dialog.append(header, body, footer);
    let opener;
    let returnFocus;

    function close() {
      if (beforeClose?.() !== false) dialog.close();
    }

    dialog.addEventListener("cancel", (event) => {
      event.preventDefault();
      close();
    });

    dialog.addEventListener("close", () => {
      if (dialog.open) return;
      const target = typeof returnFocus === "function" ? returnFocus() : returnFocus;
      for (const node of [target, opener]) {
        if (node?.isConnected && !node.disabled) {
          node.focus();
          break;
        }
      }
    });

    function update({title, fields = [], content, actions}) {
      const focusInsideContent = body.contains(document.activeElement) || footer.contains(document.activeElement);
      titleNode.textContent = title;
      body.replaceChildren();
      if (fields.length) {
        const description = element("dl", "bf-detail-fields");
        for (const field of fields) {
          const item = element("div", "bf-detail-field");
          item.dataset.wide = String(Boolean(field.wide));
          const value = element("dd");
          appendValue(value, field.value ?? "—");
          item.append(element("dt", "", field.label), value);
          description.append(item);
        }
        body.append(description);
      }
      appendValue(body, content);
      const buttons = actions ?? [{label: "关闭", variant: "secondary", onClick: close}];
      footer.replaceChildren(...buttons.map((button) => button instanceof Node ? button : createButton(button)));
      footer.hidden = !buttons.length;
      if (dialog.open && focusInsideContent) closeButton.focus();
    }

    function open(config) {
      if (!dialog.open) opener = document.activeElement;
      returnFocus = config.returnFocus;
      update(config);
      if (!dialog.open) dialog.showModal();
    }

    return {element: dialog, open, update, close};
  }

  window.BsoftPC = Object.freeze({
    createShell, createButton, setButtonState, createFilterBar, createTable, createPagination, createDetailDialog
  });
})();
