test probe_run_xsht_trace_and_expect { |ctx|
  let out = test.expect(ctx, "print 5", status: 0)?
  assert out.stdout == "5\n"
  assert out.success

  let traced = test.run_xsht_trace(ctx, r"""print 1
""")?
  assert traced.stdout == "1\n"
  assert traced.success
  assert traced.status == 0

  let echoed = test.run_xsht_trace(ctx, r"""print ${args[0]}
""", [], ["hello"])?
  assert echoed.stdout == "hello\n"

  let failing = test.run_xsht_trace(ctx, r"""assert false
""")?
  assert ! failing.success
  assert failing.status != 0
}
