Сгенерируй набор тестовых сценариев для программного компонента.

Компонент: {{ component_id }}
Описание:
{{ component_description }}

{% if params.coverage == "all" %}
Покрой все режимы: nominal (штатный), boundary (граничный), emergency (аварийный). Распредели тест-кейсы между этими режимами.
{% else %}
Генерируй тест-кейсы только для режима: {{ params.coverage }}.
{% endif %}
Максимальное число тест-кейсов: {{ params.max_test_cases }}.
{% if params.extra_context %}

Дополнительный контекст от инициатора:
{{ params.extra_context }}
{% endif %}

Контекст из базы знаний (нормативы и документация). Каждый фрагмент помечен chunk_id — указывай их в поле source_chunks тех кейсов, которые на них опираются:
{% if chunks %}
{% for chunk in chunks %}
[chunk_id: {{ chunk.chunk_id }}] источник: {{ chunk.source_name }}{% if chunk.source_page is not none %}, стр. {{ chunk.source_page }}{% endif %}{% if chunk.section_path %}, раздел: {{ chunk.section_path }}{% endif %}
{{ chunk.text }}

{% endfor %}
{% else %}
Контекст не найден — опирайся только на описание компонента и не выдумывай числовые пороги.
{% endif %}
