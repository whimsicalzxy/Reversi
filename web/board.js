const $ = id => document.getElementById(id);
const board = $("board");
const USER_KEY = "reversi.username";
let username = "";
let loginLoading = false;
let registering = false;
let state;
let confirmedState;
let mode = "local";
let level = "normal";
let aiType = "traditional";
const levelDetails = {
    traditional: {easy:"搜索深度 3", normal:"搜索深度 5", hard:"搜索深度 6"},
    neural: {easy:"第 20 轮 · 50 次 MCTS", normal:"第 80 轮 · 100 次 MCTS", hard:"第 200 轮 · 150 次 MCTS"}
};
let busy = false;
let thinking = false;
let invalidCell = null;
let actionId = 0;

function apiURL(path, nextMode = mode) {
    return path + "?" + new URLSearchParams({username, mode: nextMode});
}

function storedUsername() {
    try { return localStorage.getItem(USER_KEY) || ""; }
    catch { return ""; }
}

function rememberUsername(value) {
    try {
        if (value) localStorage.setItem(USER_KEY, value);
        else localStorage.removeItem(USER_KEY);
    } catch { /* The current tab still works without browser storage. */ }
}

function showLogin(message = "") {
    actionId++;
    username = "";
    state = confirmedState = undefined;
    mode = "local";
    aiType = "traditional";
    level = "normal";
    busy = thinking = false;
    invalidCell = null;
    $("game-view").hidden = true;
    $("login-view").hidden = false;
    $("subtitle").textContent = "黑白棋对战";
    document.body.classList.add("login-mode");
    $("login-error").textContent = message;
    $("login-error").hidden = !message;
}

function setRegisterMode(enabled) {
    registering = enabled;
    $("login-title").textContent = enabled ? "注册 Reversi ID" : "欢迎来到 Reversi";
    $("username").placeholder = enabled ? "请输入要注册的 ID" : "请输入你的 ID";
    $("login-button").textContent = enabled ? "注册并开始游戏 →" : "开始游戏 →";
    $("account-prompt").textContent = enabled ? "已有 ID？" : "还没有 ID？";
    $("register-toggle").textContent = enabled ? "返回登录" : "注册";
    $("login-error").hidden = true;
}

async function login(value) {
    if (loginLoading) return;
    const name = value.trim();
    if (!name) {
        $("login-error").textContent = "请输入 ID";
        $("login-error").hidden = false;
        return;
    }
    loginLoading = true;
    $("login-button").disabled = true;
    $("register-toggle").disabled = true;
    $("username").disabled = true;
    $("login-error").hidden = true;
    try {
        const res = await fetch(registering ? "/api/register" : "/api/login", {
            method: "POST", headers: {"Content-Type":"application/json"},
            body: JSON.stringify({username:name}),
        });
        if (res.status === 400) throw new Error("请输入 1～24 个有效字符");
        if (res.status === 404 && !registering) {
            rememberUsername("");
            throw new Error("该 ID 尚未注册，请先注册。");
        }
        if (res.status === 409 && registering) throw new Error("该 ID 已被注册，请换一个或返回登录。");
        if (!res.ok) throw new Error(registering ? "注册失败，请重试" : "登录失败，请检查本地服务");
        username = (await res.json()).username;
        setRegisterMode(false);
        await load("local", ++actionId);
        rememberUsername(username);
        $("current-user").textContent = username;
        $("history-link").href = "history.html?" + new URLSearchParams({username});
        $("login-view").hidden = true;
        $("game-view").hidden = false;
        document.body.classList.remove("login-mode");
        if (location.search) history.replaceState(null, "", location.pathname);
        render();
    } catch (error) {
        showLogin(error.message || (registering ? "注册失败，请重试" : "登录失败，请重试"));
    } finally {
        loginLoading = false;
        $("login-button").disabled = false;
        $("register-toggle").disabled = false;
        $("username").disabled = false;
    }
}

function canPass() {
    return mode === "ai" && state && !state.gameover && state.cur === 1 && state.legal.length === 0;
}

function render() {
    const ai = mode === "ai";
    $("ai-types").hidden = !ai;
    $("levels").hidden = !ai;
    const locked = Boolean(ai && state?.ai_type && !state.gameover);
    $("level-detail").textContent = levelDetails[aiType][level] +
        (locked ? " · 本局已锁定" : ai && state?.gameover ? " · 下一局生效" : "");
    $("switch-user").disabled = busy;
    $("subtitle").textContent = ai ? (aiType === "neural" ? "深度学习 AI" : "传统 AI") : "本地双人对局";
    document.querySelectorAll("[data-mode], [data-level], [data-ai-type]").forEach(button => {
        button.disabled = busy || (locked && !button.dataset.mode);
        const selected = button.dataset.mode ? button.dataset.mode === mode : button.dataset.aiType ? button.dataset.aiType === aiType : button.dataset.level === level;
        button.setAttribute("aria-pressed", selected);
    });
    $("reset").disabled = !state || (busy && !thinking);
    $("undo").disabled = busy || !state?.can_undo || state.gameover;
    const needsPass = Boolean(canPass()) && !thinking;
    $("pass").hidden = !needsPass;
    $("pass").disabled = !needsPass || busy;
    $("move-error").hidden = invalidCell === null;
    document.querySelector(".legend").hidden = !state || state.gameover || thinking || needsPass;
    if (!state) return;
    const {black, white, cur, gameover} = state;
    const active = thinking ? -1 : cur;
    for (const [id, score, player] of [["black",black,1],["white",white,-1]]) {
        $(id).querySelector("strong").textContent = score;
        $(id).classList.toggle("active", !gameover && active === player);
    }
    const player = ai ? (cur === 1 ? "你（黑方）" : "电脑（白方）") : (cur === 1 ? "黑方" : "白方");
    const result = black === white ? "平局" : black > white ? "黑方胜" : "白方胜";
    $("turn").textContent = thinking && !gameover ? "电脑思考中…" : gameover ? "对局结束 · " + result : needsPass ? "你没有合法落点" : "轮到" + player;
    $("pos").textContent = gameover ? "终局比分　" + black + " ∶ " + white : thinking ? "等待电脑落子" :
        needsPass ? "点击左侧「跳过回合」，电脑才会继续落子" : state.passes ? "对方无合法落点，" + player + "继续" : "请选择落子位置";
    const legal = new Set(state.legal.map(([r,c]) => r * 8 + c));
    state.board.flat().forEach((value,i) => {
        const cell = board.children[i];
        const hint = !thinking && (!ai || cur === 1) && legal.has(i);
        cell.classList.toggle("legal",hint);
        cell.classList.toggle("invalid", i === invalidCell);
        const last = state.last_move;
        cell.classList.toggle("last", last && i === last[0] * 8 + last[1]);
        cell.disabled = gameover || busy || needsPass || (ai && cur !== 1);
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

async function load(nextMode, requestId = actionId) {
    const res = await fetch(apiURL("/api/state", nextMode));
    if (!res.ok) throw new Error();
    const nextState = await res.json();
    if (requestId !== actionId) return;
    state = confirmedState = nextState;
    mode = nextMode;
    if (mode === "ai" && nextState.ai_type) {
        aiType = nextState.ai_type;
        level = nextState.level;
    }
}

async function switchMode(nextMode) {
    if (!username || busy || (state && nextMode === mode)) return;
    invalidCell = null;
    busy = true;
    render();
    let failed = false;
    try {
        await load(nextMode);
    } catch {
        failed = true;
    } finally {
        busy = false;
        render();
        if (failed) {
            if (!state) $("turn").textContent = "连接失败，请检查本地服务并刷新";
            $("pos").textContent = "棋局读取失败，请重试";
        }
    }
}

function previewMove({row, col}) {
    const flips = state.flips?.[`${row},${col}`];
    if (!flips) return null;

    const player = state.cur;
    const nextBoard = state.board.map(row => row.slice());
    nextBoard[row][col] = player;
    for (const [r, c] of flips) nextBoard[r][c] = player;
    const count = flips.length;
    return {
        ...state,
        board: nextBoard,
        black: state.black + (player === 1 ? 1 + count : -count),
        white: state.white + (player === -1 ? 1 + count : -count),
        cur: -player,
        passes: 0,
        last_move: [row, col],
        legal: [],
        flips: {},
    };
}

async function play(path, move) {
    const isPass = path === "/api/pass";
    const isReset = path === "/api/reset";
    const isUndo = path === "/api/undo";
    if (!state || (busy && (!isReset || !thinking))) return;
    if (isPass && !canPass()) return;
    if (isUndo && (!state.can_undo || state.gameover)) return;
    if (move && !state.legal.some(([row, col]) => row === move.row && col === move.col)) {
        invalidCell = move.row * 8 + move.col;
        render();
        return;
    }
    invalidCell = null;
    const requestId = ++actionId;
    const previous = confirmedState;
    const preview = move && previewMove(move);
    busy = true;
    thinking = mode === "ai" && (Boolean(preview) || isPass);
    if (preview) state = preview;
    render();
    // Keep the human move visible even when the AI replies within one frame.
    const visible = thinking ? new Promise(resolve => setTimeout(resolve, 200)) : null;
    let message = "";
    try {
        const options = {method: "POST"};
        options.headers = {"Content-Type":"application/json"};
        options.body = JSON.stringify({...move, level, ai_type: aiType,
            game_id: previous.game_id, revision: previous.revision});
        const res = await fetch(apiURL(path), options);
        if (requestId !== actionId) return;
        if (res.status === 409) {
            message = "当前棋局已变化，请重新确认回合";
        } else if (res.status === 503) {
            throw new Error("深度学习 AI 不可用，请确认已安装 PyTorch 且模型文件存在");
        } else if (!res.ok) {
            throw new Error("连接失败，请检查本地服务并刷新");
        } else if (visible) {
            await visible;
        }
        if (requestId === actionId) await load(mode, requestId);
    } catch (error) {
        if (requestId === actionId) {
            state = previous;
            message = error.message || "连接失败，请检查本地服务并刷新";
        }
    } finally {
        if (requestId === actionId) {
            busy = false;
            thinking = false;
            render();
            if (message) $("pos").textContent = message;
        }
    }
}

for (let i = 0; i < 64; i++) {
    const cell = document.createElement("button");
    cell.className = "cell";
    cell.disabled = true;
    cell.addEventListener("click", () => play("/api/move", {row:Math.floor(i/8), col:i%8}));
    board.append(cell);
}
document.querySelectorAll("[data-mode]").forEach(button => button.addEventListener("click", () => switchMode(button.dataset.mode)));
document.querySelectorAll("[data-ai-type]").forEach(button => button.addEventListener("click", () => {
    aiType = button.dataset.aiType;
    render();
}));
document.querySelectorAll("[data-level]").forEach(button => button.addEventListener("click", () => {
    level = button.dataset.level;
    render();
}));
$("show-rules").addEventListener("click", () => $("rules").showModal());
$("pass").addEventListener("click", () => play("/api/pass"));
$("undo").addEventListener("click", () => play("/api/undo"));
$("reset").addEventListener("click", () => play("/api/reset"));
$("login-form").addEventListener("submit", event => {
    event.preventDefault();
    login($("username").value);
});
$("register-toggle").addEventListener("click", () => {
    setRegisterMode(!registering);
    $("username").focus();
});
$("switch-user").addEventListener("click", () => {
    $("username").value = username;
    rememberUsername("");
    showLogin();
    $("username").focus();
    $("username").select();
});
const savedUsername = new URLSearchParams(location.search).get("username") || storedUsername();
$("subtitle").textContent = "黑白棋对战";
if (savedUsername) {
    $("username").value = savedUsername;
    login(savedUsername);
} else {
    $("username").focus();
}
