const $ = id => document.getElementById(id);
const aiNames = {traditional:"传统 AI", neural:"深度学习 AI"};
const levelNames = {easy:"简单", normal:"普通", hard:"困难"};
const resultNames = {win:"胜", draw:"平", loss:"负"};
const dateFormat = new Intl.DateTimeFormat("zh-CN", {
    year:"numeric", month:"2-digit", day:"2-digit", hour:"2-digit",
    minute:"2-digit", second:"2-digit", hour12:false,
});
let records = [];

function savedUsername() {
    try { return localStorage.getItem("reversi.username") || ""; }
    catch { return ""; }
}

const username = new URLSearchParams(location.search).get("username") || savedUsername();
if (username) {
    $("history-user").textContent = "潮人ID · " + username;
    $("return-link").href = "index.html?" + new URLSearchParams({username});
}

function cells(row, values) {
    for (const value of values) {
        const cell = document.createElement("td");
        cell.textContent = value;
        row.append(cell);
    }
}

function rate(data) {
    return data.games ? (data.win_rate * 100).toFixed(1) + "%" : "—";
}

function duration(seconds) {
    const total = Math.max(0, Math.floor(seconds));
    if (total < 60) return total + " 秒";
    const minutes = Math.floor(total / 60);
    const remainder = total % 60;
    if (minutes < 60) return minutes + " 分 " + remainder + " 秒";
    return Math.floor(minutes / 60) + " 时 " + (minutes % 60) + " 分";
}

function renderStats(data) {
    for (const field of ["games","wins","draws","losses"]) {
        $("total-" + field).textContent = data.total[field];
    }
    $("total-rate").textContent = rate(data.total);
    const rows = document.createDocumentFragment();
    for (const group of data.groups) {
        const row = document.createElement("tr");
        cells(row, [aiNames[group.ai_type], levelNames[group.level], group.games,
            group.wins, group.draws, group.losses, rate(group)]);
        row.children[3].classList.add("win");
        row.children[5].classList.add("loss");
        if (group.level === "easy") row.classList.add("group-start");
        rows.append(row);
    }
    $("stats-body").replaceChildren(rows);
}

function renderRecords() {
    const ai = $("filter-ai").value;
    const level = $("filter-level").value;
    const filtered = records.filter(match =>
        (ai === "all" || match.ai_type === ai) &&
        (level === "all" || match.level === level));
    $("record-count").textContent = "显示 " + filtered.length + " / " + records.length + " 局";
    $("record-table").hidden = filtered.length === 0;
    $("empty-records").hidden = filtered.length !== 0;
    const rows = document.createDocumentFragment();
    for (const match of filtered) {
        const row = document.createElement("tr");
        cells(row, [dateFormat.format(new Date(match.finished_at)),
            aiNames[match.ai_type], levelNames[match.level],
            match.black_score + " : " + match.white_score,
            resultNames[match.result], duration(match.duration_seconds)]);
        row.children[3].classList.add("record-score");
        const badge = document.createElement("span");
        badge.className = "result-badge " + match.result;
        badge.textContent = resultNames[match.result];
        row.children[4].replaceChildren(badge);
        rows.append(row);
    }
    $("records-body").replaceChildren(rows);
}

async function loadHistory() {
    if (!username) {
        $("history-status").textContent = "请先返回棋盘输入潮人ID。";
        return;
    }
    try {
        const res = await fetch("/api/history?" + new URLSearchParams({username}));
        if (!res.ok) {
            throw new Error(res.status === 401 ? "未找到该潮人ID，请返回棋盘登录。" : "读取战绩失败，请稍后刷新重试。");
        }
        const data = await res.json();
        $("history-user").textContent = "潮人ID · " + data.username;
        records = data.matches;
        renderStats(data);
        renderRecords();
        $("history-status").hidden = true;
        $("history-content").hidden = false;
    } catch (error) {
        $("history-status").textContent = error.message || "读取战绩失败，请稍后刷新重试。";
    }
}

$("filter-ai").addEventListener("change", renderRecords);
$("filter-level").addEventListener("change", renderRecords);
loadHistory();
