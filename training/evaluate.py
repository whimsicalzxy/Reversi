from agents.model import PolicyValueNet
import torch
from agents.mcts import search
from game.state import GameState
from game.engine import has_move, pass_turn, apply_move, get_score
from main import show_board
from agents.minimax import best_move
import random
import time
from copy import deepcopy
import csv

def human_choose_move (state) :
    name = "黑棋" if state.cur_player == 1 else "白棋"
    moves = has_move(state.board, state.cur_player)
    while True:
        try:
            row, col = input(f"{name}落子（行 列）：").split()
            row, col = int(row), int(col)
        except ValueError:
            print("请输入两个整数，例如 2 3")
        else:
            if (row, col) in moves:
                return row, col
            else:
                print("这个位置不能落子")
def load_model (path) :
    model = PolicyValueNet()
    data = torch.load(path, map_location = "cpu", weights_only = True)
    model.load_state_dict(data["model_state_dict"])
    model.eval()
    return model
def neural_ai_choose_move (state, model, num_simulations, c_puct = 1.0) :
    node = search(state, model, num_simulations, c_puct)
    max_n = 0
    best_move = None
    for move, edge in node.children.items():
        if edge.n > max_n:
            max_n = edge.n
            best_move = move
    return best_move
def make_neural_player (round_id, num_simulations) :
    model = load_model(f"checkpoints/model_{round_id:04d}.pt")
    return lambda state: neural_ai_choose_move(state, model, num_simulations)
def random_move (state) :
    return random.choice(has_move(state.board, state.cur_player))

def get_player (mode) :
    info = {
        "type": mode,
        "round": None,
        "simulations": None,
        "depth": None
    }
    if mode == "1":
        level_neural = int(input("请选择神经网络训练轮次："))
        num_simulations = int(input("请选择MCTS模拟次数（2~100）："))
        info["round"] = level_neural
        info["simulations"] = num_simulations
        return make_neural_player(level_neural, num_simulations), info
    if mode == "2":
        depth_minimax = int(input("请选择Minimax模型搜索深度（1 ~ 8）："))
        info["depth"] = depth_minimax
        return lambda state: best_move(state, depth_minimax), info
    if mode == "3":
        return random_move, info
    if mode == "4":
        return human_choose_move, info

def make_opening (num_moves, rng) :
    state = GameState()
    for i in range(num_moves):
        moves = has_move(state.board, state.cur_player)
        move = rng.choice(moves)
        apply_move(state, *move)
    return state
def play_game (black_player, white_player, show = True, initial_state = None) :
    state = deepcopy(initial_state) if initial_state else GameState()
    players = {1 : black_player, -1 : white_player}
    if show:
        show_board(state.board)
    while not state.game_over:
        if not has_move(state.board, state.cur_player):
            if show:
                name = "黑棋" if state.cur_player == 1 else "白棋"
                print(f"{name}无合法落点，跳过本回合")
            pass_turn(state)
            continue
        row, col = players[state.cur_player](state)
        if not apply_move(state, row, col):
            raise ValueError("Invalid move")
        if show == True:
            show_board(state.board)
    black, white = get_score(state.board)
    if show:
        print(f"black: {black}, white: {white}")
        print("winner is BLACK!" if black > white else ("Tie!" if black == white else "winner is WHITE!"))
    return state

def make_timed_player (player) :
    stats = {"time": 0.0, "move": 0}
    def choose_move(state):
        start = time.perf_counter()
        row, col = player(state)
        stats["time"] += time.perf_counter() - start
        stats["move"] += 1
        return row, col
    return choose_move, stats

def evaluate_players (player1, player2, num_game, opening_moves = 6, seed = 20261225) :
    p1, stats1 = make_timed_player(player1)
    p2, stats2 = make_timed_player(player2)
    player = {0: p1, 1: p2}
    win = draw = lose = 0
    score_diff = 0
    results = []
    rng = random.Random(seed)
    for i in range(num_game):
        start = time.perf_counter()
        if not (i % 2):
            initial_state = make_opening(opening_moves, rng)
        state = play_game(player[i % 2], player[(i + 1) % 2], False, initial_state)
        black, white = get_score(state.board)
        s1, s2 = (white, black) if i % 2 else (black, white)
        win += s1 > s2
        draw += s1 == s2
        lose += s1 < s2
        results.append((i + 1, s1, s2))
        score_diff += s1 - s2
        elapsed = time.perf_counter() - start
        print(f"Game {i + 1}/{num_game}: {s1}:{s2} | {elapsed:.2f} s")
    play_data = {
        "wins": win,
        "draws": draw,
        "losses": lose,
        "win_rate": win/num_game,
        "avg_diff": score_diff / num_game,
        "avg_time_player1": stats1["time"] / stats1["move"],
        "avg_time_player2": stats2["time"] / stats2["move"],
        "results": results
    }
    return play_data

def benchmark_model (round_id, num_simulations, num_game, depths = (3, 5, 6)):
    player_neural = make_neural_player(round_id, num_simulations)
    results = {}
    for depth in depths:
        print(f"开始测试 Minimax depth = {depth}")
        player_minimax = lambda state: best_move(state, depth)
        result = evaluate_players(player_neural, player_minimax, num_game)
        results[depth] = result
    return results
def show_result (data) :
    print(f"胜 / 平 / 负 ：{data["wins"]} / {data["draws"]} / {data["losses"]}")
    print(f"胜率：{data["win_rate"]:.2%}")
    print(f"平均净{"胜" if data["avg_diff"] > 0 else "负"}：{abs(data["avg_diff"]):.2f} 子")
    print(f"玩家1平均单步耗时：{data["avg_time_player1"]:.4f} s")
    print(f"玩家2平均单步耗时：{data["avg_time_player2"]:.4f} s")
    print()
    print("详细比分（玩家1：玩家2）：")
    for result in data["results"]:
        num, s1, s2 = result
        print(f"Game {num}： {s1} : {s2}")
def log_evaluation (result, info1, info2) :
    with open("checkpoints/evaluation_log.csv", "a", encoding = "utf-8", newline = "") as f:
        writer = csv.writer(f)
        list1 = list(info1.values())
        list2 = list(info2.values())
        list3 = [value for key, value in result.items() if key != "results"]
        writer.writerow(list1 + list2 + list3)

if __name__ == "__main__":
    torch.set_num_threads(1)
    mode = int(input("请选择功能：\n1. 单局对弈\n2. 批量对弈\n3. Minimax 棋力标准测试\n"))
    log = input("是否记录本次评测（Yes / No）：")
    if mode == 1:
        agent1, agent2 = input("请选择模式（输入对战双方）：\n1. 神经网络\n2. Minimax模型\n3. 随机模型\n4. 人\n输入数字即可\n").split()
        player1, _ = get_player(agent1)
        player2, _ = get_player(agent2)
        state = play_game(player1, player2, True)
    if mode == 2:
        agent1, agent2 = input("请选择模式（输入对战双方）：\n1. 神经网络\n2. Minimax模型\n3. 随机模型\n输入数字即可\n").split()
        num_game = int(input("对局数："))
        random_start = int(input("随机开局步数（0 ~ 10）："))
        player1, info1 = get_player(agent1)
        player2, info2 = get_player(agent2)
        result = evaluate_players(player1, player2, num_game, random_start)
        show_result(result)
        if log == "Yes":
            log_evaluation(result, info1, info2)
    if mode == 3:
        level_neural = int(input("请选择神经网络训练轮次："))
        num_simulations = int(input("请选择MCTS模拟次数（2~100）："))
        num_game = int(input("对局数："))
        results = benchmark_model(level_neural, num_simulations, num_game)
        info1 = {
            "type": 1,
            "round": level_neural,
            "simulations": num_simulations,
            "depth": None
        }
        for depth in results:
            print(f"Minimax depth: {depth}")
            show_result(results[depth])
            if log == "Yes":
                info2 = {
                    "type": 2,
                    "round": None,
                    "simulations": None,
                    "depth": depth
                }
                log_evaluation(results[depth], info1, info2)
    
