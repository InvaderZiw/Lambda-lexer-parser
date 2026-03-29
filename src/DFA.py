from collections.abc import Callable
from dataclasses import dataclass
from itertools import product
try:
    import pandas as pd
except ModuleNotFoundError:
    pass

from typing import TypeVar, Generic
from functools import reduce


STATE = TypeVar("STATE")
OTHER_STATE = TypeVar("OTHER_STATE")

@dataclass
class DFA(Generic[STATE]):
    S: set[str]
    K: set[STATE]
    q0: STATE
    d: dict[tuple[STATE, str], STATE]
    F: set[STATE]
    

    def accept(self, word: str) -> bool:
        current_state = self.q0
        for c in word:
            if (current_state, c) in self.d:
                current_state = self.d[(current_state)]
            else:
                return False
        if current_state in self.F:
            return True
        else:
            return False

    # predecesorii unei stari pe un anumit caracter
    def predecessors(self, character: str, state: STATE) -> set[STATE]:
        pred_state: set[STATE] = set()
        for s in self.K:
            if self.d[(s, character)] == state:
                pred_state.add(s)
        return pred_state

    def minimize(self) -> 'DFA[STATE]':
        lst = list(self.K)
        mapped_states: dict[STATE, int] = {}
        for i in range(len(lst)):
            mapped_states[lst[i]] = i
        # schimbari din stari precum s0 s1 sau 012345 in numere pentru a fi mai usor de fct matricea
        new_dfa = self.remap_states(lambda state: mapped_states[state])
       
        # matrice care sa aiba {'x', 'v', ' '(gol/liber), 'b'}
        # 'x' marked 'v' visited ' ' liber si 'b' blocked (nu umblam acolo)
        matrix = []
        L = len(new_dfa.K)
        for i in range(L):
            row = []
            for j in range(L):
                if j > i:
                    if (i in new_dfa.F and j not in new_dfa.F) or \
                        (i not in new_dfa.F and j in new_dfa.F):
                        row.append('x')
                    else:
                        row.append(' ')
                else:
                    row.append('b')
            matrix.append(row)
        # for row in matrix:
        #      print("| " + " | ".join(str(x) for x in row) + " |")
        while True:
            check = True
            for row in matrix:
                if 'x' in row:
                    check = False
            if check:
                break
            for i in range(L):
                for j in range(L):
                    if j <= i:
                        continue
                    else:
                        if matrix[i][j] == 'x':
                            matrix[i][j] = 'v'
                            for c in new_dfa.S:
                                pred_i = new_dfa.predecessors(c, i)
                                pred_j = new_dfa.predecessors(c, j)
                                if len(pred_i) == 0 or len(pred_j) == 0:
                                    continue
                                else:
                                    for state_i in pred_i:
                                        for state_j in pred_j:
                                            if state_i >= state_j:
                                                if matrix[state_j][state_i] == ' ':
                                                    matrix[state_j][state_i] = 'x'
                                            else:
                                                if matrix[state_i][state_j] == ' ':
                                                    matrix[state_i][state_j] = 'x'
        # for row in matrix:
        #     print("| " + " | ".join(str(x) for x in row) + " |")
            # print(f"raw dfa {new_dfa}")
        for i in range(L):
            for j in range(L):
                if matrix[i][j] == ' ':
                    # i ~ j
                    if i == new_dfa.q0: # dam remove la j state ca q0 nu are predecesori
                        if j in new_dfa.K:
                            new_dfa.K.remove(j)
                        if j in new_dfa.F:
                            new_dfa.F.remove(j)
                        for (state, c), res_state in list(new_dfa.d.items()):
                            if res_state == j:
                                new_dfa.d[(state, c)] = i
                            if state == j:
                                new_dfa.d.pop((state, c))
                    else:
                        if i in new_dfa.K:
                            new_dfa.K.remove(i)
                        if i in new_dfa.F:
                            new_dfa.F.remove(i)
                        for (state, c), res_state in list(new_dfa.d.items()):
                            if res_state == i:
                                new_dfa.d[(state, c)] = j
                            if state == i:
                                new_dfa.d.pop((state, c))

        # nu ne mai ramane decat sa elminiam starile care nu au niciun predecesor decat pe ei insis (toate)
        for state in list(new_dfa.K):
            if len(new_dfa.K) == 1:
                break
            if state == new_dfa.q0:
                continue
            pred = {p for c in new_dfa.S for p in new_dfa.predecessors(c, state)}
            # print(f"predecesors for the state {state} has {pred}")
            if len(pred) == 1 and state in pred:
                new_dfa.K.remove(state)
                if state in new_dfa.F:
                    new_dfa.F.remove(state)
                for c in new_dfa.S:
                    new_dfa.d.pop((state, c))
        return new_dfa

    def remap_states(self, f: Callable[[STATE], 'OTHER_STATE']) -> 'DFA[OTHER_STATE]':
        new_K: set[OTHER_STATE] = set()
        new_F: set[OTHER_STATE] = set()
        new_q0: OTHER_STATE = f(self.q0)
        new_delta: dict[tuple[OTHER_STATE, str], OTHER_STATE] = {}
        for state in self.K:
            new_K.add(f(state))
            if state in self.F:
                new_F.add(f(state))
        for (state, c), res_state in self.d.items():
            new_delta[(f(state), c)] = f(res_state)
        return DFA(
            self.S,
            new_K,
            new_q0,
            new_delta,
            new_F
        )
