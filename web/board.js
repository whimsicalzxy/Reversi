const board = document.querySelector("#board");
const pos = document.querySelector("#pos");
const grid = [];
for (let row = 0; row < 8; row++) {
    grid.push(Array(8).fill(0));
}
grid[3][3] = grid[4][4] = -1;
grid[3][4] = grid[4][3] = 1;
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