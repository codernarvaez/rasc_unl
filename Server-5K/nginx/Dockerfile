# Nginx con la configuración copiada dentro de la imagen
# (evita problemas de permisos/SELinux con bind mounts en el servidor).
FROM nginx:1.27-alpine
RUN rm -f /etc/nginx/conf.d/default.conf
COPY server5k.conf /etc/nginx/conf.d/server5k.conf
COPY admin_allow.conf /etc/nginx/snippets/admin_allow.conf
