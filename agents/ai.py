from agents.minimax import best_move

depths = {"easy" : 3, "normal" : 5, "hard" : 8}

def traditional_ai_choose_move (state, level) :
    depth = depths[level]
    return best_move(state, depth)