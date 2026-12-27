let s = run.status sh -c "printf child-err >&2; exit 3"
print s.exit_code()?
