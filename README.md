# SIGIC | Sistema Inteligente de Gerenciamento da Infraestrutura da Colônia

Atividade Integradora da Fase 4 (FIAP), missão Aurora Siger. **Grupo 38:** Jean Melo.

## Sobre o projeto

O SIGIC representa a base marciana como um **grafo**: os oito módulos são os vértices e as onze conexões (cabo de energia e enlace de dados) são as arestas, com dois pesos cada, distância em metros e tempo de transmissão em milissegundos. Sobre essa rede, o sistema:

- calcula **caminhos mínimos** com Dijkstra, por distância (energia) ou por tempo (dados);
- **explora a rede** com BFS e DFS;
- detecta **conexões e módulos críticos**, cuja falha divide a base;
- mede a **eficiência da distribuição de energia**;
- **simula** falha de conexão, racionamento por prioridade e expansão da rede;
- aplica um **modelo matemático** da perda de energia nos cabos e encontra, por derivada, a seção de cabo que minimiza o gasto total.

![Rede da colônia](arquivos_auxiliares/rede_colonia.png)

## Como executar

Requisito: Python 3.8 ou superior. Nenhuma biblioteca é necessária.

```bash
python3 codigo_fonte.py
```

Menu:

```
1) Visualizar a rede da colônia
2) Consultar um módulo
3) Caminho mínimo entre dois módulos (Dijkstra)
4) Explorar a rede (BFS e DFS)
5) Detectar conexões e módulos críticos
6) Distribuição de energia e eficiência da rede
7) Simular situações operacionais
8) Modelo matemático e otimização
9) Demonstração completa
0) Sair
```

A opção 9 executa todas as funcionalidades com valores de exemplo. A saída completa está em [`arquivos_auxiliares/exemplo_execucao.txt`](arquivos_auxiliares/exemplo_execucao.txt).

## Exemplo

```
 3. CAMINHO MÍNIMO: ENE -> MED
De Armazenamento de Energia para Suporte Médico

Menor distância (Dijkstra):  ENE -> HAB -> MED
   119 m de cabo | perda de 56 W ao entregar 6.0 kW (0.94%)
Menor tempo de dados (Dijkstra):  ENE -> CTR -> HAB -> MED
   6 ms de transmissão
Menos saltos (BFS):  ENE -> CTR -> MED
   2 conexões percorridas
```

## Arquivos da entrega

| Arquivo | Conteúdo |
|---|---|
| `codigo_fonte.py` | arquivo principal do sistema |
| `arquivos_auxiliares/` | exemplo de execução e imagem da rede |
| `rede_colonia.pdf` | diagrama da rede, matriz de adjacência e rotas de energia |
| `documentacao_complementar.pdf` | infraestrutura, grafo, algoritmos, estruturas de dados, modelagem e sustentabilidade |
| `link_video.txt` | link do vídeo de apresentação |
