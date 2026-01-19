#!/usr/bin/env python
"""
FastAPI server runner script with environment configuration.

Usage:
    python run_api.py                    # Development mode
    python run_api.py --production       # Production mode
    python run_api.py --host 0.0.0.0 --port 8080
"""

import argparse
import sys
import os

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))


def main():
    parser = argparse.ArgumentParser(description="Run PaddleOCR FastAPI server")
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="Host to bind (default: 0.0.0.0)"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port to bind (default: 8000)"
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Number of worker processes (default: 1)"
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        default=True,
        help="Enable auto-reload (development mode)"
    )
    parser.add_argument(
        "--production",
        action="store_true",
        help="Run in production mode (disables reload, increases workers)"
    )
    parser.add_argument(
        "--log-level",
        default="info",
        choices=["debug", "info", "warning", "error", "critical"],
        help="Logging level (default: info)"
    )
    parser.add_argument(
        "--access-log",
        action="store_true",
        default=False,
        help="Enable access logging"
    )

    args = parser.parse_args()

    # Adjust settings for production mode
    if args.production:
        args.reload = False
        if args.workers == 1:
            args.workers = 4
        print("🚀 Starting in PRODUCTION mode")
    else:
        print("🔧 Starting in DEVELOPMENT mode")

    # Import uvicorn
    try:
        import uvicorn
    except ImportError:
        print("❌ uvicorn not installed. Install with: pip install uvicorn[standard]")
        sys.exit(1)

    # Display startup information
    print(f"📍 Host: {args.host}")
    print(f"🔌 Port: {args.port}")
    print(f"👷 Workers: {args.workers}")
    print(f"🔄 Auto-reload: {args.reload}")
    print(f"📊 Log level: {args.log_level}")
    print(f"\n📚 API Documentation:")
    print(f"   Swagger UI: http://{args.host}:{args.port}/api/docs")
    print(f"   ReDoc: http://{args.host}:{args.port}/api/redoc")
    print(f"   Health Check: http://{args.host}:{args.port}/health")
    print("\n" + "="*60 + "\n")

    # Run the server
    uvicorn.run(
        "src.api.main:app",
        host=args.host,
        port=args.port,
        workers=args.workers if not args.reload else 1,  # reload only works with 1 worker
        reload=args.reload,
        log_level=args.log_level,
        access_log=args.access_log,
        proxy_headers=args.production,
        forwarded_allow_ips="*" if args.production else None,
    )


if __name__ == "__main__":
    main()
