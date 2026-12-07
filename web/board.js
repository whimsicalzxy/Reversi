const board = document.querySelector("#board");
const pos = document.querySelector("#pos");
const turn = document.querySelector("#turn");
const resetbutton = document.querySelector("#reset");

function draw(grid, gameover) {
    board.replaceChildren();
    for (let r = 0; r < 8; r++) {
        for (let c = 0; c < 8; c++) {
            const cell = document.createElement("div");
            cell.className = "cell";
            const piece = document.createElement("div");
            if (grid[r][c] == 1)
                piece.className = "piece black";
            if (grid[r][c] == -1)
                piece.className = "piece white";
            if (grid[r][c])
                cell.append(piece);
            cell.addEventListener("click",() => {
                if(gameover) return;
                pos.textContent = "行" + (r + 1) + "，列" + (c + 1);
                playMove(r, c).catch(console.error);
            });
            board.append(cell);
        }
    }
}
async function loadState() {
    const res = await fetch("/api/state");
    if (!res.ok)
        throw new Error("HTTP " + res.status);
    const data = await res.json();
    draw(data.board, data.gameover);
    if(data.gameover) {
        let result = "平局";
        if (data.black > data.white)
            result = "黑棋胜";
        else if (data.white > data.black)
            result = "白棋胜";
        turn.textContent = "对局结束  " + result;
        pos.textContent = "黑棋" + data.black + "， 白棋" + data.white;
        return;
    }
    if (data.cur === 1)
        turn.textContent = "当前玩家：黑棋";
    else
        turn.textContent = "当前玩家：白棋";
}
async function playMove(r, c) {
    const move = {row : r, col : c};
    const res = await fetch("/api/move", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify(move)
    });
    if (res.status === 409) {
        pos.textContent = "这个位置不能落子，请重新选择";
        return;
    }
    if (!res.ok) {
        throw new Error("HTTP " + res.status);
    }
    await loadState();
}
loadState().catch(console.error);

async function resetgame() {
    resetbutton.disabled = true;
    try {
        const res = await fetch("/api/reset", {method : "POST"});
        if(!res.ok)
            throw new Error("HTTP " + res.status);
        await loadState();
        pos.textContent = "请点击棋格";
    } finally {
        resetbutton.disabled = false;
    }
}
resetbutton.addEventListener("click", () => {
    resetgame().catch(console.error);
})