# House style

### HOUSE-1 Use the logging module, never print
Library and tool code logs via `logging.getLogger(__name__)`. *Why:* print bypasses log levels and our log shipping.

### HOUSE-2 CLI entry points return an int exit code
`main()` returns an int and is called as `raise SystemExit(main())`. *Why:* consistent exit codes in CI.
