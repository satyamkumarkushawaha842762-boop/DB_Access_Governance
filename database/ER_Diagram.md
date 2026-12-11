
erDiagram
    DEPARTMENTS ||--o{ USERS : contains
    USERS ||--o{ ACCESS_REQUESTS : submits
    DATABASES ||--o{ ACCESS_REQUESTS : requested_for
    ADMINS ||--o{ ACCESS_REQUESTS : reviews
    ACCESS_REQUESTS ||--o| ACCESS_GRANTS : creates
    USERS ||--o{ ACCESS_GRANTS : receives
    DATABASES ||--o{ ACCESS_GRANTS : applies_to
    ADMINS ||--o{ AUDIT_LOGS : records
    USERS o|--o{ AUDIT_LOGS : performs
    ADMINS ||--o{ SECURITY_RISKS : reports
    USERS o|--o{ SECURITY_RISKS : associated_with
    DATABASES o|--o{ SECURITY_RISKS : associated_with
