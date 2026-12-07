const board = document.querySelector("#board");
const pos = document.querySelector("#pos");
function draw(grid) {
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
                pos.textContent = "行" + (r + 1) + "，列" + (c + 1);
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
    draw(data.board);
}

loadState().catch(console.error);