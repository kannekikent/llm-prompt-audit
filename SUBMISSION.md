# Навигация по проекту

- [Quality CI: проверки поведения, данных и синтаксиса](../../actions/workflows/quality.yml). Запускается автоматически при push и pull request. В журнале видны названия тестов, число проверенных пар и диагностика ошибок.
- [Project CI: формирование отчёта](../../actions/workflows/project.yml). Откройте успешный запуск и скачайте артефакт **paired-prompt-audit**: он содержит `report.md`, `summary.json` и `pairs.csv`, заново созданные во время запуска. Для скачивания артефактов GitHub может потребовать вход.
- В [README](README.md) описаны проект, новый вклад, ограничения и локальный запуск. В [AI_MODELS.md](AI_MODELS.md) указаны исследуемая модель и помощник.

Ошибки тестов и проверки данных не подавляются; демонстрационные падения не создавались.

Проверенные запуски для коммита `1355723`:

- [Успешный Quality CI](https://github.com/kannekikent/llm-prompt-audit/actions/runs/47690932943).
- [Успешный Project CI](https://github.com/kannekikent/llm-prompt-audit/actions/runs/47690932875).
- [Скачать артефакт paired-prompt-audit](https://github.com/kannekikent/llm-prompt-audit/actions/runs/47690932875/artifacts/16003814830).
