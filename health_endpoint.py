# Add a health check endpoint to app.py
@app.route('/health')
def health_check():
    """Health check endpoint for Docker"""
    try:
        # Simple database check
        conn = sqlite3.connect(Config.DATABASE_PATH)
        conn.execute('SELECT 1')
        conn.close()
        return {'status': 'healthy', 'timestamp': datetime.now().isoformat()}, 200
    except Exception as e:
        return {'status': 'unhealthy', 'error': str(e)}, 500
