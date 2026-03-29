from typing import Any, List
from .NFA import NFA

EPSILON = ''
CONCAT = 'epstein' # punct gros folosit drept simbol ptr concaternare

def get_prio(operator):
    if operator in '*?+':
        return 3
    elif operator == CONCAT:
        return 2
    elif operator == '|':
        return 1
    return -1

def should_insert_concat(a, b, charachters):
    return (a in charachters and b in charachters) or \
    (a in charachters and b == '(') or \
    (a == ')' and b in charachters) or \
    (a == ')' and b == '(') or \
    (a in '+*?' and (b in charachters or b == '('))

def parse_regex(regex: str):

    # dam desugar la regex
    small_letters_expended = [chr(c) for c in range(ord('a'), ord('z') + 1)]
    big_letters_expended = [chr(c) for c in range(ord('A'), ord('Z') + 1)]
    numbers = [chr(c) for c in range(ord('0'), ord('9') + 1)]
    regex = regex.replace('[a-z]', "(" + "|".join(small_letters_expended) + ")")
    regex = regex.replace('[A-Z]', "(" + "|".join(big_letters_expended) + ")")
    regex = regex.replace('[0-9]', "(" + "|".join(numbers) + ")")

    # tokenizam
    tokens = list(regex)
    characters: set[str] = set()

    # retusam ca sa ne fie ok in token
    # eps
    i = 0
    while i < len(tokens) - 2:
        if tokens[i] == 'e' and tokens[i + 1] == 'p' and tokens[i + 2] == 's':
            tokens[i] = 'eps'
            del tokens[i + 1]
            del tokens[i + 1]
        elif i > 0 and tokens[i - 1] == '\\' and tokens[i] == 'e' and tokens[i + 1] == 'p' and tokens[i+2] == 's':
            del tokens[i - 1]
        else:
            i += 1

    # delete la spatii
    i = 0
    while i < len(tokens) - 1:
        if tokens[i] != '\\' and tokens[i + 1] == ' ':
            del tokens[i + 1]
        else:
            i += 1

    # escapari
    i = 0
    if len(tokens) != 1:  # iar ca pentru LAMBDA == "\\" crapa (minunat...)
        while i < len(tokens):
            if tokens[i] == '\\':
                tokens[i + 1] = '\\' + tokens[i + 1]
                del tokens[i]
            else:
                i += 1
    for token in tokens:
        if token not in '()?+*|':
            characters.add(token)

    # e timpul sa inseram operatorul de concat
    res_tokens = []
    for i in range(len(tokens) - 1):
        res_tokens.append(tokens[i])
        a = tokens[i]
        b = tokens[i + 1]
        # luam cazurile
        if should_insert_concat(a, b, characters):
            res_tokens.append(CONCAT)

    # append la ultimu element ca for ul e pana la N - 2
    res_tokens.append(tokens[-1])

    output = []
    op_stack = [] # stack cu operatii

    # formatam din infix in postfix ca ulterior sa ne folosim de o stiva ca sa scoatem ce
    # sub-regex tre sa transformam prima data
    for token in res_tokens:
        if token in characters or token in '*+?':
            output.append(token)
        elif token == '(':
            op_stack.append(token)
        elif token == ')':
            while op_stack and op_stack[-1] != '(':
                output.append(op_stack.pop())
            if op_stack:  # schimbat la etapa 2 ca na... testele la regex au fost mai forgiving
                op_stack.pop()
        else:
            while op_stack and op_stack[-1] in ('|' + CONCAT) and get_prio(op_stack[-1]) >= get_prio(token):
                output.append(op_stack.pop()) 
            op_stack.append(token)
    
    while op_stack:
        output.append(op_stack.pop())

    # formam alfabetul, adica scapam de escapari
    the_alphabet = set()
    for element in characters:
        if element.startswith('\\') and element != "\\":
            the_alphabet.add(element[1:])
        else:
            the_alphabet.add(element)

    # daca totul a mers bine, si regexul e facut cum trebuie
    # ar trebui sa pot iau fiecare element din output si 
    # sa formez regex-ul pas cu pas in ordinea din output
    regex_stack: list[Regex] = []
    for element in output:
        if element in characters:
            regex_stack.append(Char(element))
        if element == 'eps':
            regex_stack.append(Epsilon())
        if element == '|':
            left = regex_stack.pop()
            right = regex_stack.pop()
            regex_stack.append(Union(left, right))
        if element == CONCAT:
            # debugguit la etapa 2 (doamne fereste cat am stat sa ma prind ca e gresit...)
            right = regex_stack.pop()
            left = regex_stack.pop()
            regex_stack.append(Concat(left, right))
        if element == '*':
            regex_stack.append(KleeneStar(regex_stack.pop()))
        if element == '+':
            regex_stack.append(Plus(regex_stack.pop()))
        if element == '?':
            regex_stack.append(Question(regex_stack.pop()))

    # tre sa ramanem cu un element in stiva
    # daca n-am ramas cu nimic inseamna ca e limbajul vid (sau e regexul formatat prost)
    if len(regex_stack) == 0:
        res_regex = Void()
        res_regex.S = the_alphabet
        return res_regex
    res_regex = regex_stack.pop()
    res_regex.S = the_alphabet
    return res_regex


class Regex:
    state_counter = 0
    S: set = set()

    @staticmethod
    def get_state():
        Regex.state_counter += 1
        return Regex.state_counter

    def thompson(self) -> NFA[int]:
        pass
        
class Void(Regex):
    def thompson(self):
        s = self.get_state()
        f = self.get_state()
        nfa = NFA(self.S, {s, f}, s, dict(), {f})
        return nfa

class Epsilon(Regex):
    def thompson(self):
        s = self.get_state()
        f = self.get_state()
        nfa = NFA(self.S, {s, f}, s, {(s, EPSILON) : {f}}, {f})
        return nfa

class Char(Regex):
    c: str
    def __init__(self, c: str):
        super().__init__()
        self.c = c
        if c.startswith('\\') and c != '\\':
            self.c = c[1:]
    def thompson(self):
        s = self.get_state()
        f = self.get_state()
        nfa = NFA(self.S, {s, f}, s, {(s, self.c) : {f}}, {f})
        return nfa

# definirea celorlalti operatori recursiv
class Union(Regex):
    left: Regex
    right: Regex

    def __init__(self, left: Regex, right: Regex):
        super().__init__()
        self.left = left
        self.right = right

    # Override
    def thompson(self):
        NFA1 = self.left.thompson()
        NFA2 = self.right.thompson()
        new_q0 = self.get_state()
        new_f = self.get_state()

        # facem multimea noua de stari
        K = NFA1.K | NFA2.K | {new_q0, new_f}

        # facem noul delta
        new_delta = NFA1.d | NFA2.d
        new_delta[(new_q0, EPSILON)] = {NFA1.q0, NFA2.q0}
        for final_state1 in NFA1.F:
            new_set = new_delta.get((final_state1, EPSILON), set())
            new_set.add(new_f)
            new_delta[(final_state1, EPSILON)] = new_set
        for final_state2 in NFA2.F:
            new_set = new_delta.get((final_state2, EPSILON), set())
            new_set.add(new_f)
            new_delta[(final_state2, EPSILON)] = new_set
        
        # putem face acum noul NFA
        return NFA(self.S, K, new_q0, new_delta, {new_f})

class Concat(Regex):
    left: Regex
    right: Regex

    def __init__(self, left: Regex, right: Regex):
        super().__init__()
        self.left = left
        self.right = right

    def thompson(self):
        NFA1 = self.left.thompson()
        NFA2 = self.right.thompson()
        new_q0 = self.get_state()
        new_f = self.get_state()
        # facem multimea noua de stari
        K = NFA1.K | NFA2.K | {new_q0, new_f}
        
        # facem noul delta
        new_delta = NFA1.d | NFA2.d
        new_delta[(new_q0, EPSILON)] = {NFA1.q0}
        for final_state1 in NFA1.F:
            new_set = new_delta.get((final_state1, EPSILON), set())
            new_set.add(NFA2.q0)
            new_delta[(final_state1, EPSILON)] = new_set
        for final_state2 in NFA2.F:
            new_set = new_delta.get((final_state2, EPSILON), set())
            new_set.add(new_f)
            new_delta[(final_state2, EPSILON)] = new_set

        return NFA(self.S, K, new_q0, new_delta, {new_f})

class KleeneStar(Regex):
    regex: Regex
    def __init__(self, regex):
        super().__init__()
        self.regex = regex
    
    def thompson(self):
        N = self.regex.thompson()
        new_q0 = self.get_state()
        new_f = self.get_state()
        new_delta = N.d.copy()
        new_delta[(new_q0, EPSILON)] = {N.q0, new_f}
        for final_state in N.F:
            new_set = new_delta.get((final_state, EPSILON), set())
            new_set.add(new_f)
            new_set.add(N.q0)
            new_delta[(final_state, EPSILON)] = new_set
        return NFA(self.S, N.K | {new_q0, new_f}, new_q0, new_delta, {new_f})

class Plus(Regex):
    regex: Regex
    def __init__(self, regex):
        super().__init__()
        self.regex = regex
    
    def thompson(self):
        N = self.regex.thompson()
        new_q0 = self.get_state()
        new_f = self.get_state()
        new_delta = N.d.copy()
        new_delta[(new_q0, EPSILON)] = {N.q0}
        for final_state in N.F:
            new_set = new_delta.get((final_state, EPSILON), set())
            new_set.add(new_f)
            new_set.add(N.q0)
            new_delta[(final_state, EPSILON)] = new_set
        return NFA(self.S, N.K | {new_q0, new_f}, new_q0, new_delta, {new_f})

class Question(Regex):
    regex: Regex
    def __init__(self, regex):
        super().__init__()
        self.regex = regex
    
    def thompson(self):
        N = self.regex.thompson()
        new_q0 = self.get_state()
        new_f = self.get_state()
        new_delta = N.d.copy()
        new_delta[(new_q0, EPSILON)] = {N.q0, new_f}
        for final_state in N.F:
            new_set = new_delta.get((final_state, EPSILON), set())
            new_set.add(new_f)
            new_delta[(final_state, EPSILON)] = new_set
        return NFA(self.S, N.K | {new_q0, new_f}, new_q0, new_delta, {new_f})