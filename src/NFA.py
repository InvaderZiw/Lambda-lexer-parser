from .DFA import DFA
from typing import TypeVar, Generic
from dataclasses import dataclass
from collections.abc import Callable
from queue import Queue

EPSILON = ''  # this is how epsilon is represented by the checker in the transition function of NFAs
STATE = TypeVar("STATE")
OTHER_STATE = TypeVar("OTHER_STATE")

@dataclass
class NFA(Generic[STATE]):
    S: set[str]
    K: set[STATE]
    q0: STATE
    d: dict[tuple[STATE, str], set[STATE]]
    F: set[STATE]

    def recursive_epsilon_closure(self, state: STATE, pool: set[STATE]) -> set[STATE]:
        pool.add(state)
        states_to_look_for = self.d.get((state, EPSILON), None)
        if states_to_look_for is None:
            return pool
        for s in states_to_look_for:
            if s in pool:
                continue
            else:
                new_set = self.recursive_epsilon_closure(s, pool)
                pool.union(new_set)
        return pool

    def epsilon_closure(self, state: STATE) -> set[STATE]:
        return self.recursive_epsilon_closure(state, set())

    def make_new_state(self, states: set[STATE], character: str) -> set[STATE]:
        res_state = set()
        for state in states:
            states_to_look_for = self.d.get((state, character), None)
            if states_to_look_for is not None:
                for new_state in states_to_look_for:
                    res_state.update(self.epsilon_closure(new_state))
        return res_state

    def subset_construction(self) -> DFA[frozenset[STATE]]:
    
        # construim functia delta impreuna cu multimea de stari
        init = frozenset(self.epsilon_closure(self.q0))
        queue = Queue()
        queue.put(init)
        delta: dict[tuple[STATE, str], frozenset[STATE]] = {}
        two_to_K: set[frozenset[STATE]] = set()

        # adaugam sink state in caz de orice
        x = frozenset()
        two_to_K.add(init)
        two_to_K.add(x)
        for c in self.S:
            delta[(x, c)] = x
        while not queue.empty():
            state = queue.get()
            for c in self.S:
                new_state = self.make_new_state(state, c)
                new_state = frozenset(new_state)
                if len(new_state) == 0: # in cazul in care nu am putut face o tranzitie, ne duce in sink state
                    delta[(state, c)] = x
                else:
                    delta[(state, c)] = new_state
                if new_state not in two_to_K:
                    queue.put(new_state)
                    two_to_K.add(new_state)

        # construim final states
        final_states: set[frozenset[STATE]] = set()
        for state in two_to_K:
            for int_state in state:
                if int_state in self.F:
                    final_states.add(state)
                    break
        dfa = DFA(
            self.S,
            two_to_K,
            init,
            delta,
            final_states
        )
        return dfa
                
    def remap_states(self, f: 'Callable[[STATE], OTHER_STATE]') -> 'NFA[OTHER_STATE]':
        new_K: set[OTHER_STATE] = set()
        new_F: set[OTHER_STATE] = set()
        new_q0: OTHER_STATE = f(self.q0)
        new_delta: dict[tuple[OTHER_STATE, str], OTHER_STATE] = {}
        for state in self.K:
            new_K.add(f(state))
            if state in self.F:
                new_F.add(f(state))
        for (state, c), res_state in self.d:
            new_res_states: set[OTHER_STATE] = set()
            for s in res_state:
                new_res_states.add(f(s))
            new_delta[(f(state), c)] = new_res_states
            
        return NFA(
            self.S,
            new_K,
            new_q0,
            new_delta,
            new_F
        )
