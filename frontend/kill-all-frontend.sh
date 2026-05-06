#!/bin/bash
# Comprehensive frontend process killer
# Finds and terminates ALL Node.js/Next.js processes

echo "🔍 Searching for frontend processes..."
echo ""

# Find all node/npm/next processes
NODE_PROCESSES=$(ps aux | grep -E "node|next|npm" | grep -v grep | awk '{print $2}')

if [ -z "$NODE_PROCESSES" ]; then
  echo "✅ No Node.js processes found"
else
  echo "Found processes:"
  ps aux | grep -E "node|next|npm" | grep -v grep | awk '{printf "   PID %s: %s\n", $2, $11}'
  echo ""

  # Kill all found processes
  for PID in $NODE_PROCESSES; do
    echo "   Killing PID $PID..."
    kill -9 $PID 2>/dev/null
  done

  echo ""
  echo "✅ All Node.js processes terminated"
fi

# Check port 3000 specifically
echo ""
echo "🔍 Checking port 3000..."
PORT_3000=$(ss -tlnp 2>/dev/null | grep ":3000" | grep -o "pid=[0-9]*" | cut -d= -f2)

if [ -n "$PORT_3000" ]; then
  echo "   Found process $PORT_3000 on port 3000, killing..."
  kill -9 $PORT_3000 2>/dev/null
  sleep 1
fi

# Verify port is free
if ss -tlnp 2>/dev/null | grep -q ":3000"; then
  echo "   ⚠️  Port 3000 still in use"
  ss -tlnp | grep ":3000"
else
  echo "   ✅ Port 3000 is free"
fi

# Check port 3002 as well (common alternate)
echo ""
echo "🔍 Checking port 3002..."
PORT_3002=$(ss -tlnp 2>/dev/null | grep ":3002" | grep -o "pid=[0-9]*" | cut -d= -f2)

if [ -n "$PORT_3002" ]; then
  echo "   Found process $PORT_3002 on port 3002, killing..."
  kill -9 $PORT_3002 2>/dev/null
  sleep 1
  echo "   ✅ Port 3002 freed"
else
  echo "   ✅ Port 3002 is free"
fi

# Final verification
echo ""
echo "🔍 Final verification..."
REMAINING=$(ps aux | grep -E "node|next|npm" | grep -v grep | wc -l)

if [ "$REMAINING" -eq 0 ]; then
  echo "✅ All frontend processes terminated successfully"
  echo ""
  echo "You can now start fresh with:"
  echo "   cd frontend && npm run dev"
else
  echo "⚠️  Warning: $REMAINING processes still running:"
  ps aux | grep -E "node|next|npm" | grep -v grep
fi
