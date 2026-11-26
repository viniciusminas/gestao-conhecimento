T28 | TEXT-TO-SQL COM GEMINI (GOOGLE) | 23/11/2026
==================================================

ARQUIVOS PARA O PROJETO EXISTENTE
- inteligencia.py (substitua a versão OpenAI; faça um backup)
- camada_semantica.py (substitua a versão OpenAI; faça um backup)
- schema.yaml (mantido, pode conservar o seu existente)
- teste_sem_api.py (opcional para testes)

NÃO ALTERE function.py, streamlit_app.py OU AS OUTRAS AULAS.

1. Acesse https://aistudio.google.com/apikey e crie uma chave da Gemini API.
2. No arquivo T28/.streamlit/secrets.toml, insira no INICIO, fora de [connections.postgresql]:
   GEMINI_API_KEY = "SUA_CHAVE_GEMINI"
   Não envie a chave nem publique o secrets.toml no Git.
3. O pacote usa a biblioteca 'openai' que você já instalou, com o endpoint
   compatível do Google. Se necessário: python -m pip install openai
4. Inicie: python -m streamlit run streamlit_app.py
5. Abra Chat with Data, digite uma pergunta, clique Gerar SQL com Gemini,
   revise e depois clique Executar consulta SQL.

PERGUNTAS PARA TESTAR
- Qual o faturamento total por país, ordenado do maior para o menor?
- Quais as 10 cidades com maior lucro?
- Como evoluíram as vendas por mês?

O Gemini 2.5 Flash está listado no nível gratuito da Gemini Developer API,
mas a disponibilidade e a cota dependem do projeto, região e elegibilidade.
O nível gratuito pode usar conteúdo para melhoria dos produtos Google.
Seu Data Warehouse não é enviado ao Gemini: apenas o esquema das colunas e a pergunta.
SQL sempre revisável. Execução somente-leitura numa cópia SQLite em memória.

Importante: este pacote foi validado em sintaxe, sem chave real de Gemini.
A geração online depende do acesso e limites da sua conta Google AI Studio.
