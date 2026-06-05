Преобразуй ручной тестовый сценарий в исполняемый автотест.

Компонент: {{ component_id }}
Описание:
{{ component_description }}

Исходный ручной тест-кейс:
{{ source_manual_test }}

Целевой язык: {{ target_language }}
Тест-фреймворк: {{ test_framework }}

Контекст из базы знаний (chunk_id указывай в поле source_chunks):
{% if chunks %}
{% for chunk in chunks %}
[chunk_id: {{ chunk.chunk_id }}] источник: {{ chunk.source_name }}{% if chunk.source_page is not none %}, стр. {{ chunk.source_page }}{% endif %}
{{ chunk.text }}

{% endfor %}
{% else %}
Контекст не найден — опирайся на исходный ручной тест и описание компонента.
{% endif %}

Требования:
- В поле test_cases верни структурированное представление исходного ручного теста: один или несколько кейсов с шагами (action/expected), значением regime и parameter_refs.
- В поле auto_test_code помести полный компилируемый код автотеста на языке {{ target_language }} с использованием фреймворка {{ test_framework }}.
- В поле test_framework запиши значение "{{ test_framework }}".
- В поле summary дай краткое описание того, что проверяет автотест.
