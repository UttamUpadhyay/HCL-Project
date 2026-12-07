# Project architecture

    flowchart LR
        A[Raw expense CSV] --> B[Python validation and cleaning]
        C[Monthly budget CSV] --> D[Python budget comparison]
        B --> E[Cleaned expense data]
        E --> D
        E --> F[Monthly and category summaries]
        D --> G[Budget comparison output]
        F --> H[Reports and charts]
        G --> H
        E --> I[Oracle insert script]
        E --> J[Power BI expense input]
        C --> K[Power BI budget input]
        J --> L[Power BI star model]
        K --> L
        M[Category and month dimensions] --> L
        L --> N[Interactive dashboard]

The same cleaned transaction file feeds Python summaries, Oracle inserts, and the Power BI expense fact. Python applies the financial sign convention consistently. The Oracle and Power BI deliverables are prepared for execution, but their external applications were not available during this build.
