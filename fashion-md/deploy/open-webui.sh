#!/bin/bash
# Open WebUI를 이 기기 안에서만 띄운다. 모델은 Claude API(OpenAI 호환 주소), 도구는 패션 MD MCP 서버
export DATA_DIR=${DATA_DIR:-./owui-data}
export WEBUI_AUTH=False
export ENABLE_OLLAMA_API=False
export OPENAI_API_BASE_URL=https://api.anthropic.com/v1
export OPENAI_API_KEY="${ANTHROPIC_API_KEY:?키를 환경 변수로 넣는다}"
export ENABLE_OPENAI_API=True
export RAG_EMBEDDING_MODEL_AUTO_UPDATE=False
export BYPASS_EMBEDDING_AND_RETRIEVAL=True
export TOOL_SERVER_CONNECTIONS='[{"type":"mcp","url":"http://127.0.0.1:8765/mcp","path":"","auth_type":"none","key":"","config":{"enable":true},"info":{"id":"fashionmd","name":"패션 MD 그래프","description":"시즌 판매, 색, 소재, 교훈 그래프 조회"}}]'
export DEFAULT_LOCALE=ko-KR
exec open-webui serve --host 127.0.0.1 --port 8080
