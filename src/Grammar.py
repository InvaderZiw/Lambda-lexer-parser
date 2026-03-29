from .ParseTree import ParseTree
EPSILON = ""

class Grammar:

    @classmethod
    def fromFile(cls, file_name: str):
        with open(file_name, 'r') as f:
            V = set()
            R = set()
            S = None
            line = f.readline().strip()
            while line:
                v, rest = line.split(": ")
                V.add(v)
                if not S:
                    S = v

                alternatives = rest.split("|")
                for alt in alternatives:
                    if " " in alt:
                        n1, n2 = alt.split(" ")
                        V.add(n1)
                        V.add(n2)
                        R.add((v, n1, n2))
                    else: 
                        V.add(alt)
                        R.add((v, alt, None))
            
                line = f.readline().strip()

        return cls(V, R, S)
    
    def __init__(self, V: set[str], R: set[tuple[str, str, str|None]], S: str):
        self.V = V # multimea de neterminali si terminali
        self.R = R # regulile (in FNC)
        self.S = S # simbolul de start
    
    def give_right_what_takes_in_for_terminals(self, token: tuple): # tuplu(TOKEN, terminal)
        res = {}
        # iteram prin setul de reguli ca sa gasim ce neterminali ne dau nou terminalul din token
        for rule in self.R:
            if token[0] == rule[1] and rule[2] == None: # verific daca terminalul poate fi generat de vreun neterminal
                res[rule[0]] = ParseTree(rule[1], token)
        return res

    def give_right_what_takes_in(self, elements: tuple):
        # n-am alta idee decat sa iterez prin setul de reguli ca sa gasesc ce terminal genereaza
        # terminalii din elements
        for rule in self.R:
           if elements == (rule[1], rule[2]):
               return rule[0]
        return None
    
    def combine(self, elements1: dict[str, ParseTree], elements2: dict[str, ParseTree]): # momentan combina da numele la nod
        res = {}
        # iteram prin lista de chei ca sa facem toate combinatiile posibile
        for elem1 in elements1:
            for elem2 in elements2:

                # luam non_terminalul care genereaza ceilalti 2 nonterminali
                non_terminal = self.give_right_what_takes_in((elem1, elem2))
                if non_terminal != None:

                    # nu mai avem decat sa face Tree-ul 
                    tree = ParseTree(non_terminal, None)
                    tree.add_children(elements1[elem1])
                    tree.add_children(elements2[elem2])
                    res[non_terminal] = tree
        return res
                
    def cykParse(self, lexed_words: list[tuple[str, str]]) -> ParseTree:
        matrix: list[list[dict[str, ParseTree]]] = [] # matrice de dictionare

        # convertirea terminalilor in non-terminali
        # tokenul din outputul de la lexer este terminalul din gramatica 
        lexed_words_without_spaces = list(filter(lambda x : x[0] != 'SPACE', lexed_words))
         # print(lexed_words_without_spaces)
        begin = list(map(self.give_right_what_takes_in_for_terminals, lexed_words_without_spaces)) # lista de inceput
         # print(lst)
        matrix.append(begin)

        # efectiv dp ul pentru a face tabelul...
        for k in range(1, len(lexed_words_without_spaces)):
            new_line = []
            for i in range(len(matrix[k - 1]) - 1):
                new_set_to_add = {}
                for j in range(k):
                    new_set_to_add |= self.combine(matrix[j][i], matrix[k - j - 1][i + j + 1])
                new_line.append(new_set_to_add)
            matrix.append(new_line)

        # for row in matrix:
        #     print("| " + " | ".join(str(x) for x in row) + " |")
        final_hope = matrix.pop()[0]
        if self.S not in final_hope:
            return False
        return final_hope[self.S]
