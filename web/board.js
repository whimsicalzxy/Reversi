const $ = id => document.getElementById(id);
const board = $("board");
let state;
let confirmedState;
let mode = "local";
let level = "normal";
let busy = false;
let thinking = false;
let invalidCell = null;
let actionId = 0;

function render() {
    const ai = mode === "ai";
    $("levels").hidden = !ai;
    $("subtitle").textContent = ai ? "人机对局" : "本地双人对局";
    document.querySelectorAll("[data-mode], [data-level]").forEach(button => {
        button.disabled = busy;
        const selected = button.dataset.mode ? button.dataset.mode === mode : button.dataset.level === level;
        button.setAttribute("aria-pressed", selected);
    });
    $("reset").disabled = !state || (busy && !thinking);
    $("move-error").hidden = invalidCell === null;
    document.querySelector(".legend").hidden = !state || state.gameover || thinking;
    if (!state) return;
    const {black, white, cur, gameover} = state;
    const active = thinking ? -1 : cur;
    for (const [id, score, player] of [["black",black,1],["white",white,-1]]) {
        $(id).querySelector("strong").textContent = score;
        $(id).classList.toggle("active", !gameover && active === player);
    }
    const player = ai ? (cur === 1 ? "你（黑方）" : "电脑（白方）") : (cur === 1 ? "黑方" : "白方");
    const result = black === white ? "平局" : black > white ? "黑方胜" : "白方胜";
    $("turn").textContent = thinking && !gameover ? "电脑思考中…" : gameover ? "对局结束 · " + result : "轮到" + player;
    $("pos").textContent = gameover ? "终局比分　" + black + " ∶ " + white : thinking ? "等待电脑落子" :
        state.passes ? "对方无合法落点，" + player + "继续" : "请选择落子位置";
    const legal = new Set(state.legal.map(([r,c]) => r * 8 + c));
    state.board.flat().forEach((value,i) => {
        const cell = board.children[i];
        const hint = !thinking && (!ai || cur === 1) && legal.has(i);
        cell.classList.toggle("legal",hint);
        cell.classList.toggle("invalid", i === invalidCell);
        const last = state.last_move;
        cell.classList.toggle("last", last && i === last[0] * 8 + last[1]);
        cell.disabled = gameover || busy || (ai && cur !== 1);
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
    const res = await fetch(`/api/state?mode=${nextMode}`);
    if (!res.ok) throw new Error();
    const nextState = await res.json();
    if (requestId !== actionId) return;
    state = confirmedState = nextState;
    mode = nextMode;
}

async function switchMode(nextMode) {
    if (busy || (state && nextMode === mode)) return;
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
    if (!state || (busy && (move || !thinking))) return;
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
    thinking = mode === "ai" && Boolean(preview);
    if (preview) state = preview;
    render();
    // Keep the human move visible even when the AI replies within one frame.
    const visible = thinking ? new Promise(resolve => setTimeout(resolve, 200)) : null;
    let message = "";
    try {
        const options = {method: "POST"};
        if (move) {
            options.headers = {"Content-Type":"application/json"};
            options.body = JSON.stringify({...move, level, game_id: previous.game_id});
        }
        const res = await fetch(`${path}?mode=${mode}`, options);
        if (requestId !== actionId) return;
        if (res.status === 409 && move) {
            invalidCell = move.row * 8 + move.col;
        } else if (!res.ok) {
            throw new Error();
        } else if (visible) {
            await visible;
        }
        if (requestId === actionId) await load(mode, requestId);
    } catch {
        if (requestId === actionId) {
            state = previous;
            message = "连接失败，请检查本地服务并刷新";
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
document.querySelectorAll("[data-level]").forEach(button => button.addEventListener("click", () => {
    level = button.dataset.level;
    render();
}));
$("reset").addEventListener("click", () => play("/api/reset"));
switchMode(mode);
