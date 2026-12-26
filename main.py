from game.state import GameState
from game.engine import apply_move, get_score, pass_turn

def show_board (board) :
    symbols = {0 : ".", 1 : "B", -1 : "W"}
    print ("  0 1 2 3 4 5 6 7")
    for r, row in enumerate(board) :
        elements = []
        for element in row:
            elements.append (symbols[element])
        print(r, " ".join(elements))

def main () :
    game = GameState()
    show_board(game.board)
    while not game.game_over :
        name = "黑棋" if game.cur_player == 1 else "白棋"
        if pass_turn(game):
            print(f"{name}无合法落点，跳过本回合")
            continue
        try:
            row, col = input(f"{name}落子（行 列）：").split()
            row, col = int(row), int(col)
        except ValueError:
            print("请输入两个整数，例如 2 3")
        else:
            if apply_move(game, row, col):
                show_board(game.board)
            else:
                print("这个位置不能落子")

    black, white = get_score(game.board)
    print(f"终局：黑棋 {black}，白棋 {white}")
    print("黑棋胜！" if black > white else ("白棋胜！" if white > black else "平局"))

if __name__ == "__main__" :
    main()