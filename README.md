# BAC BO ANALYTICS 5.0 — Android

Aplicação Android baseada na lógica do BAC BO ANALYTICS 5.0.

## Funcionalidades
- Registar Jogador, Banca e Empate
- Estatísticas gerais, da sessão ativa e últimas 20 rodadas
- Desfazer último registo da sessão
- Criar, consultar, comparar, mudar e renomear sessões
- Gráfico estatístico em barras de texto
- Exportar CSV
- Backup e restauro JSON
- Relatório TXT

Os dados são guardados no espaço privado da aplicação Android (`user_data_dir`).

## Compilação
O GitHub Actions compila o APK através do workflow:
`.github/workflows/build-android.yml`

No GitHub, abrir **Actions**, escolher **Build BAC BO ANALYTICS 5.0 APK** e executar **Run workflow**.
Depois de concluído, descarregar o artefacto `BAC-BO-ANALYTICS-5.0-APK`.
