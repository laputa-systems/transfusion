pure last_signal() -> Int {
  let table = process.signals()
  table[-1].number
}
pure five() -> Bool {
  let _ = time.seconds(5)
  true
}
print last_signal()
