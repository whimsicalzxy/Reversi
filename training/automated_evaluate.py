from training.evaluate import (
    make_neural_player,
    evaluate_players,
    show_result,
    log_evaluation
)
import torch

def main():
    torch.set_num_threads(1)

    num_simulations = 100
    num_game = 50

    player1 = make_neural_player(100, num_simulations)
    info1 = {
        "type": 1,
        "round": 100,
        "simulations": num_simulations,
        "depth": None
    }

    for i in range(10):
        round_id = 10 * i

        player2 = make_neural_player(round_id, num_simulations)
        info2 = {
            "type": 1,
            "round": round_id,
            "simulations": num_simulations,
            "depth": None
        }

        print(f"\nModel 100 vs Model {round_id}")

        result = evaluate_players(player1, player2, num_game)
        show_result(result)
        log_evaluation(result, info1, info2)


if __name__ == "__main__":
    main()