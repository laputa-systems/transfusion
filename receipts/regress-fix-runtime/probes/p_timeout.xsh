let rows = run.stream --bytes --timeout=100ms sh -c "exec 1>&-; exec sleep 10" ?
for chunk in rows { io.write_stdout_bytes(chunk)? }
