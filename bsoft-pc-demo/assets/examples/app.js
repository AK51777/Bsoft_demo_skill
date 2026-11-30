(function () {
  "use strict";

  const {createShell, createButton, createFilterBar, createTable, createPagination, createDetailDialog} = window.BsoftPC;
  const {issues, tickets} = window.BsoftExampleData;
  const businessTime = new Intl.DateTimeFormat("sv-SE", {
    timeZone: "Asia/Shanghai", year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", hourCycle: "h23"
  });
  const formatTime = (stamp) => businessTime.format(new Date(stamp));
  const issueState = (record) => record.history.at(-1).state;
  const syntheticDay = "2026-11-27";
  let nextDemoAction = Date.parse(syntheticDay + "T10:30:00+08:00");
  let feedbackTimer;

  function node(tag, className, text) {
    const result = document.createElement(tag);
    if (className) result.className = className;
    if (text != null) result.textContent = text;
    return result;
  }

  const tones = {
    "待整改": "warning", "待复核": "info", "已归档": "success",
    "待派工": "warning", "处理中": "info", "已完成": "success"
  };
  function statusTag(state) {
    const tag = node("span", "example-status", state);
    tag.dataset.tone = tones[state];
    return tag;
  }

  function summary(label, value, wide = false) {
    return {label, value, wide};
  }

  const scenarios = {
    quality: {
      title: "质控问题台账",
      module: "质量管理",
      operator: "科室质控联络员",
      records: issues,
      scopeKey: "department",
      scopeLabel: "科室",
      searchLabel: "问题关键词",
      searchPrompt: "问题编号或描述",
      search: (row) => [row.id, row.subject, row.category],
      states: ["待整改", "待复核", "已归档"],
      state: issueState,
      columns: [
        {key: "id", label: "问题编号", width: "148px"},
        {key: "department", label: "科室", width: "112px"},
        {key: "subject", label: "问题描述"},
        {key: "category", label: "问题类型", width: "112px"},
        {key: "registeredAt", label: "登记时间", width: "150px", render: formatTime},
        {key: "priority", label: "级别", width: "72px"},
        {key: "state", label: "整改状态", width: "96px", render: (_, row) => statusTag(issueState(row))}
      ],
      details: (row) => [
        summary("问题编号", row.id), summary("整改状态", statusTag(issueState(row))),
        summary("责任科室", row.department), summary("登记时间", formatTime(row.registeredAt)),
        summary("问题类型", row.category), summary("级别", row.priority),
        summary("问题描述", row.subject, true)
      ]
    },
    equipment: {
      title: "设备维修工单",
      module: "设备管理",
      operator: "设备科调度员",
      records: tickets,
      scopeKey: "building",
      scopeLabel: "楼栋",
      searchLabel: "工单关键词",
      searchPrompt: "工单号、设备名称或编号",
      search: (row) => [row.id, row.asset, row.assetCode],
      states: ["待派工", "处理中", "已完成"],
      state: (row) => row.state,
      columns: [
        {key: "id", label: "工单编号", width: "148px"},
        {key: "asset", label: "设备名称"},
        {key: "building", label: "楼栋", width: "92px"},
        {key: "department", label: "报修部门", width: "120px"},
        {key: "effort", label: "预计工时（分钟）", width: "136px", align: "right"},
        {key: "reportedAt", label: "报修时间", width: "150px", render: formatTime},
        {key: "state", label: "工单状态", width: "96px", render: statusTag}
      ],
      details: (row) => [
        summary("工单编号", row.id), summary("工单状态", statusTag(row.state)),
        summary("设备编号", row.assetCode), summary("设备名称", row.asset),
        summary("楼栋", row.building), summary("报修部门", row.department),
        summary("报修时间", formatTime(row.reportedAt)), summary("优先级", row.priority),
        summary("预计工时", row.effort + " 分钟"), summary("故障描述", row.fault, true)
      ]
    }
  };

  const shell = createShell({
    systemName: "院内业务工作台",
    items: [
      {key: "quality", label: scenarios.quality.title, icon: "▤"},
      {key: "equipment", label: scenarios.equipment.title, icon: "▧"}
    ],
    workspaceTabs: {
      renderPage: mount,
      onChange(key) {
        const config = scenarios[key];
        shell.update({operator: config?.operator, breadcrumbs: config ? [config.module, config.title] : []});
        document.title = config ? config.title + " · 院内业务工作台" : "院内业务工作台";
        showFeedback();
      }
    }
  });
  const modal = createDetailDialog();
  document.getElementById("app").append(shell.element, modal.element);

  function showFeedback(text) {
    const target = document.getElementById("feedback");
    window.clearTimeout(feedbackTimer);
    target.replaceChildren();
    if (!text) return;
    const message = node("div", "example-message", text);
    const icon = node("span", "example-message-icon", "✓");
    icon.setAttribute("aria-hidden", "true");
    message.prepend(icon);
    target.append(message);
    feedbackTimer = window.setTimeout(() => target.replaceChildren(), 1500);
  }

  function historySection(record) {
    const section = node("section", "example-section example-history");
    const list = node("ol");
    for (const entry of record.history) {
      const event = node("li");
      const meta = node("div", "example-history-meta");
      const when = node("time", "", formatTime(entry.at));
      when.dateTime = entry.at;
      meta.append(node("strong", "", entry.action), node("span", "example-history-actor", entry.actor), when);
      event.append(meta, node("p", "", entry.note));
      list.append(event);
    }
    section.append(node("h3", "", "处理记录"), list);
    return section;
  }

  function countItem(label, count) {
    const group = node("div", "example-count");
    group.append(node("dt", "", label), node("dd", "", count));
    return group;
  }

  function mount(key, panel) {
    const config = scenarios[key];
    let filters = {scope: "", state: "", query: ""};
    let page = 1;
    let pageSize = 5;
    const stats = node("section", "example-stats");
    const statsHeading = node("div", "example-stats-heading");
    const counts = node("dl", "example-counts");
    statsHeading.append(node("h2", "", "状态统计"),
      node("span", "example-scope", "按" + config.scopeLabel + "和关键词统计"));
    stats.append(statsHeading, counts);
    const list = node("section", "example-results");
    list.setAttribute("aria-label", "筛选与明细");

    const scopes = [...new Set(config.records.map((record) => record[config.scopeKey]))].sort((a, b) => a.localeCompare(b, "zh-CN"));
    const options = (values, all) => [
      {value: "", label: all},
      ...values.map((value) => ({value, label: value}))
    ];
    const filter = createFilterBar({
      fields: [
        {name: "scope", type: "select", label: config.scopeLabel, options: options(scopes, "全部" + config.scopeLabel), width: "148px"},
        {name: "state", type: "select", label: "状态", options: options(config.states, "全部状态"), width: "134px"},
        {name: "query", type: "search", label: config.searchLabel, placeholder: config.searchPrompt, width: "216px"}
      ],
      onSubmit: (values) => {
        filters = values;
        page = 1;
        render();
      }
    });
    const table = createTable({
      label: config.title, columns: config.columns, striped: true, onDetail: openRecord,
      emptyText: "未找到符合条件的记录"
    });
    const pager = createPagination({
      pageSizes: [5, 10, 20], allowJump: true,
      onChange: (next) => {
        page = next.page;
        pageSize = next.pageSize;
        render();
      }
    });
    list.append(filter.element, table.element, pager.element);
    panel.append(stats, list);

    function render() {
      const query = filters.query.trim().toLocaleLowerCase("zh-CN");
      const scoped = config.records.filter((record) =>
        (!filters.scope || record[config.scopeKey] === filters.scope) &&
        (!query || config.search(record).some((value) => value.toLocaleLowerCase("zh-CN").includes(query)))
      );
      const stateCounts = new Map(config.states.map((state) => [state, 0]));
      for (const record of scoped) {
        const state = config.state(record);
        stateCounts.set(state, stateCounts.get(state) + 1);
      }
      counts.replaceChildren(countItem("范围内记录", scoped.length),
        ...config.states.map((state) => countItem(state, stateCounts.get(state))));
      const matching = filters.state ? scoped.filter((row) => config.state(row) === filters.state) : scoped;
      page = Math.min(page, Math.max(1, Math.ceil(matching.length / pageSize)));
      const offset = (page - 1) * pageSize;
      table.render(matching.slice(offset, offset + pageSize));
      pager.render({page, pageSize, total: matching.length});
    }

    function rectificationForm(record) {
      const form = node("form", "example-section example-rectification");
      form.id = "rectification";
      form.noValidate = true;
      const noteLabel = node("label", "", "整改说明（必填）");
      noteLabel.htmlFor = "rectification-note";
      const note = node("textarea", "bf-control");
      note.id = "rectification-note";
      note.rows = 2;
      note.required = true;
      note.maxLength = 240;
      note.placeholder = "填写已采取的整改措施";
      const error = node("p", "example-validation", "请输入整改说明。");
      error.id = "rectification-validation";
      error.hidden = true;
      error.setAttribute("role", "alert");
      note.setAttribute("aria-describedby", error.id);
      note.addEventListener("input", () => {
        if (!note.value.trim()) return;
        error.hidden = true;
        note.removeAttribute("aria-invalid");
      });
      form.append(noteLabel, note, error);
      form.addEventListener("submit", (event) => {
        event.preventDefault();
        if (issueState(record) !== "待整改") return;
        const description = note.value.trim();
        if (!description) {
          note.setAttribute("aria-invalid", "true");
          error.hidden = false;
          note.focus();
          return;
        }
        const latest = Date.parse(record.history.at(-1).at);
        const actionTime = Math.max(nextDemoAction, latest + 60000);
        nextDemoAction = actionTime + 60000;
        record.history.push({
          action: "提交整改", state: "待复核", at: new Date(actionTime).toISOString(),
          actor: record.department + "联络员", note: description
        });
        render();
        modal.close();
        showFeedback(record.id + " 整改已提交");
      });
      return form;
    }

    function openRecord(record) {
      const close = createButton({label: "关闭", variant: "secondary", onClick: modal.close});
      const actions = [close];
      let content;
      if (key === "quality") {
        content = document.createDocumentFragment();
        content.append(historySection(record));
        const editable = issueState(record) === "待整改";
        const submit = createButton({label: "提交整改", type: "submit", disabled: !editable});
        actions.unshift(submit);
        if (editable) {
          const form = rectificationForm(record);
          submit.setAttribute("form", form.id);
          content.append(form);
        }
      }
      modal.open({
        title: key === "quality" ? "质控问题详情" : "维修工单详情",
        fields: config.details(record), content, actions,
        returnFocus: () => [...table.element.querySelectorAll("[data-row-key]")]
          .find((item) => item.dataset.rowKey === record.id)?.querySelector("button")
          ?? filter.element.querySelector('button[type="submit"]')
      });
    }

    render();
  }

  shell.openPage("quality");
})();
