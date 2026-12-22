#!/bin/sh
# Sobe a versão do app: index.html (APP_VER), version.json e cache do sw.js juntos
cd "$(dirname "$0")"
v=$(($(grep -o '"v":[0-9]*' version.json | cut -d: -f2)+1))
sed -i "s/const APP_VER=[0-9]*;/const APP_VER=$v;/" index.html
sed -i "s/integra-aba-v[0-9]*'/integra-aba-v$v'/" sw.js
echo "{\"v\":$v}" > version.json
echo "versão $v"
