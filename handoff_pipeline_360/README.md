# Handoff Pipeline 360 - Datathon Hey Banco 2026

    Esta carpeta contiene los artefactos necesarios para integrar el Motor de Personalizacion 360 en un pipeline.

    ## Orden recomendado

    1. Revisar `reports/reporte_04_motor_personalizacion_360.pdf`.
    2. Leer `pipeline_artifacts/politica_acciones_llm.csv`.
    3. Revisar el contrato de prompt en `pipeline_artifacts/prompt_examples_llm.md`.
    4. Probar el consumo de `pipeline_artifacts/context_packs_llm_top500.jsonl`.
    5. Integrar colas por accion:
       - `cola_retencion_prioritaria.csv`
       - `cola_remediacion_operativa.csv`
       - `cola_soporte_asistido.csv`
       - `cola_cross_sell_contextual.csv`
       - `cola_monitoreo.csv`

    ## Archivos principales

    - `pipeline_artifacts/radar_cliente_360_priorizado.csv`: dataset usuario-nivel con accion, prioridad, score y contexto.
    - `pipeline_artifacts/context_packs_llm_top500.jsonl`: contexto compacto para LLM.
    - `pipeline_artifacts/politica_acciones_llm.csv`: politica auditable de decisiones.
    - `pipeline_artifacts/mapeo_topicos_refinados.csv`: traduccion de topicos a lenguaje negocio.
    - `pipeline_artifacts/experimentos_recomendados.csv`: experimentos y KPIs por accion.

    ## Contrato de integracion LLM

    El LLM debe:

    - recibir un context_pack por usuario,
    - respetar `decision_base.accion_llm`,
    - devolver JSON valido,
    - no inventar beneficios, tasas, aprobaciones o diagnosticos,
    - marcar `requiere_revision_humana=true` en casos sensibles.

    ## Nota

    Los datos originales crudos no se incluyen aqui. Esta carpeta contiene outputs procesados y artefactos de integracion.
