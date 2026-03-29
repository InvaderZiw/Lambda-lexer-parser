from .Regex import Regex, parse_regex
from .NFA import NFA, EPSILON
from functools import reduce

class Lexer:
    def __init__(self, spec: list[tuple[str, str]]):

        # mapa ca sa vedem token-urile la ce nfa uri ajung
        self.Nfas: list[tuple[str, NFA]] = list(map(lambda x : (x[0], parse_regex(x[1]).thompson()), spec))
         # print(self.Nfas)
        # tre sa facem un dictionar / functie care ia ca input o stare finala si da token ul de unde apartine
        self.token_finals = {}
        self.token_prio = {} # si asta iti ia un token si iti da prio-ul din specificatie

        # construim NFA-ul
        new_q0 = 0
        ultimate_delta = {}
        ultimate_alphabeta = set()
        ultimate_states = set()
        ultimate_states.add(new_q0)
        ultimate_final_states = set()
        ultimate_delta[(new_q0, EPSILON)] = set()
        for i, (token, nfa) in enumerate(self.Nfas):
            self.token_prio[token] = i
            ultimate_alphabeta.update(nfa.S)
            ultimate_states.update(nfa.K)
            ultimate_final_states.update(nfa.F)
            ultimate_delta[(new_q0, EPSILON)].add(nfa.q0)
            ultimate_delta |= nfa.d
            final_state = nfa.F.pop()
            nfa.F.add(final_state)
            self.token_finals[final_state] = token # oricum toate nfa au un singur final state so yeah...
        self.NFA = NFA(ultimate_alphabeta, ultimate_states, new_q0, ultimate_delta, ultimate_final_states)
         # print(self.NFA)
        self.DFA = self.NFA.subset_construction()
        # print(self.DFA)

    def get_right_token(self, states: list):
        min = states[0]
        for state in states:
            if self.token_prio[self.token_finals[min]] > self.token_prio[self.token_finals[state]]:
                min = state
        return self.token_finals[min]
    
    def lex(self, word: str) -> list[tuple[str, str]]:
        tokens = []
        last_token = None
        i = 0
        new_lines = 0
        while i < len(word):
            j = i
            current_state = self.DFA.q0
            last_final_state_saw = None
            last_index_saw = 0
            while j < len(word):

                # numaram cate caractere sunt pana ala ultimul new_line ca sa putem
                # da pozitia ultimului character cum trebuie
                if word[j] == '\n':
                    new_lines = len(word[:j + 1])
                current_state = self.DFA.d.get((current_state, word[j]), frozenset())

                # print(f"this state {current_state} is final or not: {current_state in self.DFA.F}")
                if current_state in self.DFA.F:
                    last_index_saw = j + 1
                    last_final_state_saw = current_state
                    
                # sink state (cum el este empty set la subset construcionul meu din DFA d-aia e len() == 0)
                # ne spune ca daca ne aflam in el atunci analiza lexicala s-a terminat, nu mai are rost sa continuam in DFA
                # mai departe trecem sa vede prin ce final states am vizitat
                if len(current_state) == 0:
                    break
                j += 1
            if last_final_state_saw is None:
                # print(j, new_lines)
                # print(tokens)
                if j == len(word):  # aici inseamna ca am ajuns la EOF
                    return [('', f'No viable alternative at character EOF, line {list(map(lambda x : x[1], tokens)).count('\n')}')]
                return [('', f'No viable alternative at character {j - new_lines}, line {list(map(lambda x : x[1], tokens)).count('\n')}')]
            else:
                last_token = self.get_right_token(list(filter(lambda x : x in self.token_finals, last_final_state_saw)))
                tokens.append((last_token, word[i:last_index_saw]))
            i = last_index_saw
        return tokens
