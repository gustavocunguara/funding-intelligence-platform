# Política de Segurança

- **Não** abrir Issues públicas para vulnerabilidades. Usar *Security → Report a vulnerability*
  (GitHub Private Vulnerability Reporting) ou contactar o responsável do repositório directamente.
- Segredos nunca entram no repositório. Se um segredo for commitado por engano: revogar/rodar **imediatamente**
  o segredo (apagar o commit não é suficiente) e avisar o responsável.
- A CI corre gitleaks, CodeQL, Bandit, pip-audit e npm audit em cada PR.
