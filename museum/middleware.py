from django.middleware.gzip import GZipMiddleware

COMPRESSIBLE_TYPES = (
    'text/',
    'application/json',
    'application/javascript',
    'application/xml',
    'image/svg+xml',
)


class TextGZipMiddleware(GZipMiddleware):
    """Gzip HTML and other text responses.

    Django's GZipMiddleware compresses every response, including uploaded photos
    streamed from /media/, which are already compressed: that only costs CPU and
    drops Content-Length. Static files never get here: WhiteNoise serves them,
    pre-compressed, from further up the middleware list.
    """

    def process_response(self, request, response):
        if not response.get('Content-Type', '').startswith(COMPRESSIBLE_TYPES):
            return response
        return super().process_response(request, response)
