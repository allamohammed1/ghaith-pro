def security_headers(get_response):
    def middleware(request):
        response = get_response(request)
        response["X-Frame-Options"] = "SAMEORIGIN"
        response["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(self), payment=()"
        if request.path.startswith("/api/"):
            response["Cache-Control"] = "no-store"  # tokens and personal data must not stay in caches
        return response
    return middleware
