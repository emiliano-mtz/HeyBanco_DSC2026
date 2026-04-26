# Data Contract - Motor Personalizacion 360

    ## radar_cliente_360_priorizado.csv

    Grano: 1 fila por `user_id`.

    Campos clave:

    - `user_id`: identificador anonimo de usuario.
    - `segmento_financiero`: cluster financiero macro.
    - `microsegmento_accionable`: perfil accionable.
    - `segmento_conversacional`: contacto puntual o voz intensiva.
    - `topico_refinado`: topico conversacional traducido a negocio.
    - `accion_llm`: accion base para el LLM.
    - `prioridad_llm`: alta, media, baja.
    - `score_prioridad_final`: ordenamiento dentro de colas.
    - `razon_politica`: explicacion de la regla que activo la accion.
    - `canal_sugerido`: canal operativo recomendado.
    - `objetivo`: objetivo de negocio.
    - `kpi`: metrica a mover.

    ## context_packs_llm_top500.jsonl

    Grano: 1 JSON por usuario priorizado.

    Incluye:

    - segmentos,
    - metricas,
    - decision base,
    - restricciones.

    ## colas por accion

    Cada cola es un subconjunto de usuarios filtrado por `accion_llm`.
    Debe ordenarse por `score_prioridad_final` descendente.
