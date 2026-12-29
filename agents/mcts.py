import math
from game.rules import has_move
from game.engine import get_score, pass_turn
from agents.minimax import after_move
from agents.inference import predict
from agents.encoding import encode_move
from agents.heuristic import terminal_score
from copy import deepcopy
import torch

class Node () :
    def __init__(self, state):
        self.state = state
        self.children = {}
        self.expanded = False

class Edge () :
    def __init__(self, child, p):
        self.child = child
        self.p = p
        self.n = 0
        self.w = 0
    def q(self):
        if self.n == 0:
            return 0
        else:
            return self.w/self.n

def select (node, c_puct) :
    if not node.children:
        raise ValueError("No child edges")
    total_n = 0
    for edge in node.children.values():
        total_n += edge.n
    max_score = float("-inf")
    for move, edge in node.children.items():
        if total_n == 0:
            score = edge.p
        else:
            score = edge.q() + c_puct * edge.p * math.sqrt(total_n) / (1 + edge.n)
        if score > max_score:
            best = move, edge
            max_score = score
    return best

def expand (node, model) :
    if node.expanded or node.state.game_over:
        raise ValueError("Has been here")
    p, v = predict(model, node.state)
    moves = has_move(node.state.board, node.state.cur_player)
    for r, c in moves:
        state = after_move(node.state, r, c)
        son_node = Node(state)
        edge = Edge(son_node, p[encode_move(r, c)].item())
        node.children[(r, c)] = edge
    node.expanded = True
    return v

def terminal_value (state) :
    return terminal_score(state, state.cur_player) / 1000

def backup (path, v) :
    for edge in reversed(path):
        v = -v
        edge.n += 1
        edge.w += v

def expand_pass (node) :
    if node.expanded:
        raise ValueError("Has been here")
    if node.state.game_over:
        raise ValueError("Game over")
    moves = has_move(node.state.board, node.state.cur_player)
    if moves:
        raise ValueError("Has moves")
    state = deepcopy(node.state)
    pass_turn(state)
    son_node = Node(state)
    edge = Edge(son_node, 1)
    node.children[None] = edge
    node.expanded = True
    return edge

def add_root_noise (root, alpha = 0.3, eps = 0.25) :
    length = len(root.children)
    if length <= 1:
        return
    dist = torch.distributions.Dirichlet(torch.full((length, ), alpha))
    eta = dist.sample()
    for edge, x in zip(root.children.values(), eta):
        edge.p = (1 - eps) * edge.p + eps * x.item()

def simulate (root, model, c_puct) :
    node = root
    path = []
    while True:
        if node.state.game_over:
            backup(path, terminal_value(node.state))
            break
        if not node.expanded:
            if has_move(node.state.board, node.state.cur_player):
                v = expand(node, model)
                backup(path, v)
                break
            else:
                expand_pass(node)
        move, edge = select(node, c_puct)
        path.append(edge)
        node = edge.child

def search (state, model, num_simulations, c_puct = 1.0, noise = False) :
    copy = deepcopy(state)
    node = Node(copy)
    if copy.game_over:
        return node
    for i in range(num_simulations):
        simulate(node, model, c_puct)
        if i == 0 and noise:
            add_root_noise(node)
    return node