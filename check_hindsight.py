# Run: python check_hindsight.py   -> tells you which Hindsight URL works and does a test retain + recall
import memory as M
print(M.status())
M.retain("Connectivity test: Acme Holdings shares a registered agent with Bluewave Trading.", tag="test")
print("retain OK")
print(M.recall("Who shares a registered agent?"))