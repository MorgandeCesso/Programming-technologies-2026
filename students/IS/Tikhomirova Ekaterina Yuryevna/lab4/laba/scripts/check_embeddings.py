import math
from src.clients.embeddings import embed_text
vector = embed_text("температура воды на ТЭЦ-1")
print("размерность вектора:", len(vector))
print("первые пять значений:", vector[:5])
print("длина нормализованного вектора:", math.sqrt(sum(x*x for x in vector)))
