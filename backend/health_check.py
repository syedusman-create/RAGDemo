import asyncio
from app.config import settings

async def test_all():
    results = []

    # 1. Postgres direct via asyncpg (pooler)
    try:
        from app.db import engine
        from sqlalchemy import text
        async with engine.connect() as conn:
            r = await conn.execute(text('SELECT 1 as alive'))
            results.append(('[POSTGRES POOLER]', 'OK', 'alive=' + str(r.fetchone()[0])))
    except Exception as e:
        results.append(('[POSTGRES POOLER]', 'FAIL', str(e)[:100]))

    # 2. Memory service (CREATE TABLE + SELECT)
    try:
        from app.services.memory_service import MemoryService
        ms = MemoryService()
        rows = await ms.get_memory('health-check')
        results.append(('[MEMORY SERVICE]', 'OK', 'rows=' + str(len(rows))))
    except Exception as e:
        results.append(('[MEMORY SERVICE]', 'FAIL', str(e)[:100]))

    # 3. Groq LLM
    try:
        from langchain_groq import ChatGroq
        from langchain_core.messages import HumanMessage
        llm = ChatGroq(groq_api_key=settings.GROQ_API_KEY, model_name='llama-3.3-70b-versatile', temperature=0.0)
        r = await llm.ainvoke([HumanMessage(content='Reply PONG only')])
        results.append(('[GROQ LLM]', 'OK', r.content.strip()[:40]))
    except Exception as e:
        results.append(('[GROQ LLM]', 'FAIL', str(e)[:100]))

    # 4. Router service
    try:
        from app.services.router_service import RouterService
        from app.services.explainability_service import ExplainabilityTracer
        d = await RouterService().route_query('What were Q4 sales?', history=[], tracer=ExplainabilityTracer())
        results.append(('[ROUTER]', 'OK', 'route=' + d.route + ' conf=' + str(d.confidence)))
    except Exception as e:
        results.append(('[ROUTER]', 'FAIL', str(e)[:100]))

    # 5. RAG service
    try:
        from app.services.rag_service import RAGService
        from app.services.explainability_service import ExplainabilityTracer
        r = await RAGService().run('What is the vacation policy?', '', ExplainabilityTracer())
        results.append(('[RAG]', 'OK', 'chunks=' + str(len(r.chunks)) + ' ans_len=' + str(len(r.answer))))
    except Exception as e:
        results.append(('[RAG]', 'FAIL', str(e)[:100]))

    # 6. SQL service
    try:
        from app.services.sql_service import SQLService
        from app.services.explainability_service import ExplainabilityTracer
        r = await SQLService().run('What is total revenue?', '', ExplainabilityTracer())
        results.append(('[SQL]', 'OK', 'rows=' + str(len(r.rows))))
    except Exception as e:
        results.append(('[SQL]', 'FAIL', str(e)[:100]))

    print()
    print('=' * 60)
    for name, status, detail in results:
        icon = 'V' if status == 'OK' else 'X'
        print('  [' + icon + '] ' + name.ljust(22) + ' ' + status.ljust(6) + '  ' + detail)
    print('=' * 60)
    all_ok = all(s == 'OK' for _, s, _ in results)
    print('  OVERALL: ' + ('ALL PASS' if all_ok else 'SOME FAILURES'))
    print()

asyncio.run(test_all())
