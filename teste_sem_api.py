"""Valida consultas locais sem chave de API e sem acessar o Supabase."""
import pandas as pd
from camada_semantica import executar_sql, montar_esquema

base = pd.DataFrame({
    'segmento': ['Consumer', 'Consumer', 'Corporate', 'Home Office'],
    'venda': [100, 150, 120, 70],
    'lucro': [10, 20, 8, 5],
    'quantidade': [2, 1, 1, 3],
    'data': pd.to_datetime(['2026-01-01', '2026-01-20', '2026-02-01', '2026-02-10']),
})
resultado = executar_sql(
    base, 'SELECT segmento, SUM(venda) AS faturamento FROM dw_europa '
          'GROUP BY segmento ORDER BY faturamento DESC'
)
assert list(resultado['segmento']) == ['Consumer', 'Corporate', 'Home Office']
assert list(resultado['faturamento']) == [250, 120, 70]
for consulta in ['DROP TABLE dw_europa', 'SELECT * FROM sqlite_master',
                 "SELECT load_extension('x')", 'SELECT * FROM dw_europa; DELETE FROM dw_europa']:
    try:
        executar_sql(base, consulta)
    except (ValueError, Exception):
        pass
    else:
        raise AssertionError(f'Consulta perigosa permitida: {consulta}')
assert 'venda' in montar_esquema(base)
print('Teste local aprovado: agregação correta e consultas perigosas bloqueadas.')
