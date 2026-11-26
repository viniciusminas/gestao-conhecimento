
# Como executar

### 1. Clonar o projeto

```powershell
git clone https://github.com/viniciusminas/gestao-conhecimento.git
cd gestao-conhecimento
```

### 2. Instalar as dependências

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 3. Configurar o ambiente

Criar `.streamlit/secrets.toml` com as configurações do Supabase, chave Gemini ou outra chave desejada, GLPK e demais parâmetros utilizados pela aplicação.

O arquivo não é disponibilizado no repositório por segurança.

### 4. Executar

```powershell
python -m streamlit run streamlit_app.py
```
