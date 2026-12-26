FROM mher/flower:2.2.0 AS flower
FROM grafana/grafana:12.3.0
COPY --from=flower /usr/local/ /usr/local/
COPY --from=flower /usr/lib/libffi.so.8* /usr/lib/libbz2.so.1* /usr/lib/liblzma.so.5* /usr/lib/libmpdec.so.4* /usr/lib/libsqlite3.so.0* /usr/lib/libuuid.so.1* /usr/lib/
USER root
RUN mkdir /run/flower && chown grafana /run/flower && celery flower --help >/dev/null
USER grafana
COPY start.sh /start-monitoring.sh
ENTRYPOINT ["bash", "/start-monitoring.sh"]
