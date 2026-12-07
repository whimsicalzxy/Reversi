const $ = id => document.getElementById(id);
const board = $("board");
let state;
let mode = "local";
let level = "normal";
let busy = false;

function render() {
    const ai = mode === "ai";
    $("levels").hidden = !ai;
    $("subtitle").textContent = ai ? "人机对局设置" : "本地双人对局";
    document.querySelectorAll("[data-mode]").forEach(b => b.setAttribute("aria-pressed", b.dataset.mode === mode));
    document.querySelectorAll("[data-level]").forEach(b => b.setAttribute("aria-pressed", b.dataset.level === level));
    $("reset").disabled = ai || busy || !state;
    document.querySelector(".legend").hidden = ai || !state || state.gameover;
    if (!state) return;
    const {black, white, cur, gameover} = state;
    for (const [id, score, player] of [["black",black,1],["white",white,-1]]) {
        $(id).querySelector("strong").textContent = score;
        $(id).classList.toggle("active", !ai && !gameover && cur === player);
    }
    const player = cur === 1 ? "黑方" : "白方";
    const result = black === white ? "平局" : black > white ? "黑方胜" : "白方胜";
    $("turn").textContent = ai ? "电脑棋手尚未接入" : gameover ? "对局结束 · " + result : "轮到" + player;
    $("pos").textContent = ai ? "返回双人对战可继续原棋局" : gameover ? "终局比分　" + black + " ∶ " + white :
        state.passes ? "对方无合法落点，" + player + "继续" : "请选择落子位置";
    const legal = new Set(state.legal.map(([r,c]) => r * 8 + c));
    state.board.flat().forEach((value,i) => {
        const cell = board.children[i];
        const hint = !ai && legal.has(i);
        cell.classList.toggle("legal",hint);
        const last = state.last_move;
        cell.classList.toggle("last", !ai && last && i === last[0] * 8 + last[1]);
        cell.disabled = ai || gameover || busy;
        const color = value === 1 ? "黑棋" : value === -1 ? "白棋" : hint ? "可落子" : "空格";
        cell.setAttribute("aria-label", "第" + (Math.floor(i/8)+1) + "行第" + (i%8+1) + "列，" + color);
        cell.replaceChildren();
        if (value) {
            const disc = document.createElement("span");
            disc.className = "disc " + (value === 1 ? "dark" : "light");
            cell.append(disc);
        }
    });
}

async function load() {
    const res = await fetch("/api/state");
    if (!res.ok) throw new Error();
    state = await res.json();
    render();
}

async function play(path, move) {
    if (busy || mode !== "local") return;
    busy = true;
    render();
    let message = "";
    try {
        const options = {method: "POST"};
        if (move) {
            options.headers = {"Content-Type":"application/json"};
            options.body = JSON.stringify(move);
        }
        const res = await fetch(path, options);
        if (res.status === 409) message = "这个位置不能落子，请重新选择";
        else if (!res.ok) throw new Error();
        await load();
    } catch {
        message = "连接失败，请检查本地服务并刷新";
    } finally {
        busy = false;
        render();
        if (message && mode === "local") $("pos").textContent = message;
    }
}

for (let i = 0; i < 64; i++) {
    const cell = document.createElement("button");
    cell.className = "cell";
    cell.disabled = true;
    cell.addEventListener("click", () => play("/api/move", {row:Math.floor(i/8), col:i%8}));
    board.append(cell);
}
document.querySelectorAll("[data-mode]").forEach(button => button.addEventListener("click", () => {
    mode = button.dataset.mode;
    render();
}));
document.querySelectorAll("[data-level]").forEach(button => button.addEventListener("click", () => {
    level = button.dataset.level;
    render();
}));
$("reset").addEventListener("click", () => play("/api/reset"));
load().catch(() => { $("turn").textContent = "连接失败，请检查本地服务并刷新"; });
