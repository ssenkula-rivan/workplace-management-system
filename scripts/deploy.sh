#!/bin/bash
# Deployment script for Workplace Management System

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="workplace-management-system"
DEPLOY_TYPE=${1:-"local"}  # local, staging, production
BACKUP_DB=${2:-"yes"}

echo -e "${BLUE}🚀 Starting deployment for ${PROJECT_NAME} (${DEPLOY_TYPE})${NC}"

# Function to print colored output
print_status() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

# Function to check prerequisites
check_prerequisites() {
    echo -e "${BLUE}📋 Checking prerequisites...${NC}"
    
    # Check if Docker is installed
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    # Check if Docker Compose is installed
    if ! command -v docker-compose &> /dev/null; then
        print_error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    # Check if .env file exists
    if [ ! -f .env ]; then
        print_warning ".env file not found. Creating from template..."
        cp .env.example .env 2>/dev/null || echo "Please create .env file manually"
    fi
    
    print_status "Prerequisites check completed"
}

# Function to backup database
backup_database() {
    if [ "$BACKUP_DB" = "yes" ]; then
        echo -e "${BLUE}📦 Creating database backup...${NC}"
        
        BACKUP_DIR="backups"
        BACKUP_FILE="backup_$(date +%Y%m%d_%H%M%S).sql"
        
        mkdir -p $BACKUP_DIR
        
        if docker-compose ps | grep -q db; then
            docker-compose exec -T db pg_dump -U workplace_user workplace_db > "$BACKUP_DIR/$BACKUP_FILE"
            print_status "Database backed up to $BACKUP_DIR/$BACKUP_FILE"
        else
            print_warning "Database container not running, skipping backup"
        fi
    fi
}

# Function to build and deploy
deploy_application() {
    echo -e "${BLUE}🔨 Building and deploying application...${NC}"
    
    # Pull latest images
    docker-compose pull
    
    # Build the application
    docker-compose build --no-cache
    
    # Stop existing containers
    docker-compose down
    
    # Start the services
    if [ "$DEPLOY_TYPE" = "production" ]; then
        docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
    else
        docker-compose up -d
    fi
    
    print_status "Application containers started"
}

# Function to run migrations and setup
setup_application() {
    echo -e "${BLUE}🗄️ Setting up application...${NC}"
    
    # Wait for database to be ready
    echo "Waiting for database to be ready..."
    sleep 10
    
    # Run migrations
    docker-compose exec web python manage.py migrate --settings=workplace_system.settings_production
    
    # Collect static files
    docker-compose exec web python manage.py collectstatic --noinput --settings=workplace_system.settings_production
    
    # Create superuser if it doesn't exist
    docker-compose exec web python manage.py shell --settings=workplace_system.settings_production << EOF
from django.contrib.auth.models import User
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@company.com', 'admin123')
    print('Superuser created: admin/admin123')
else:
    print('Superuser already exists')
EOF
    
    # Load initial data if needed
    if [ -f "fixtures/initial_data.json" ]; then
        docker-compose exec web python manage.py loaddata fixtures/initial_data.json --settings=workplace_system.settings_production
        print_status "Initial data loaded"
    fi
    
    print_status "Application setup completed"
}

# Function to run health checks
health_check() {
    echo -e "${BLUE}🏥 Running health checks...${NC}"
    
    # Check if containers are running
    if docker-compose ps | grep -q "Up"; then
        print_status "Containers are running"
    else
        print_error "Some containers are not running"
        docker-compose ps
        exit 1
    fi
    
    # Check web application health
    sleep 5
    if curl -f http://localhost:8000/health/ > /dev/null 2>&1; then
        print_status "Web application is healthy"
    else
        print_warning "Web application health check failed, checking logs..."
        docker-compose logs web
    fi
    
    # Check database connection
    if docker-compose exec -T db pg_isready -U workplace_user > /dev/null 2>&1; then
        print_status "Database is ready"
    else
        print_error "Database connection failed"
        exit 1
    fi
}

# Function to show deployment info
show_deployment_info() {
    echo -e "${BLUE}📊 Deployment Information${NC}"
    echo "=================================="
    echo "Project: $PROJECT_NAME"
    echo "Type: $DEPLOY_TYPE"
    echo "URL: http://localhost:8000"
    echo "Admin URL: http://localhost:8000/admin"
    echo "Database: PostgreSQL (localhost:5432)"
    
    if [ "$DEPLOY_TYPE" = "production" ]; then
        echo "SSL: Enabled (configure certificates in nginx/ssl/)"
        echo "Domain: Configure in nginx/default.conf"
    fi
    
    echo ""
    echo -e "${GREEN}🎉 Deployment completed successfully!${NC}"
    echo ""
    echo "Next steps:"
    echo "1. Visit http://localhost:8000 to access the application"
    echo "2. Login with admin credentials"
    echo "3. Configure company settings"
    echo "4. Add departments and employees"
    
    if [ "$DEPLOY_TYPE" = "production" ]; then
        echo "5. Configure SSL certificates"
        echo "6. Update domain settings"
        echo "7. Setup monitoring and backups"
    fi
}

# Function to cleanup on error
cleanup_on_error() {
    print_error "Deployment failed! Cleaning up..."
    docker-compose down
    exit 1
}

# Main deployment process
main() {
    trap cleanup_on_error ERR
    
    check_prerequisites
    backup_database
    deploy_application
    setup_application
    health_check
    show_deployment_info
}

# Run main function
main

# Additional deployment options based on type
case $DEPLOY_TYPE in
    "local")
        echo -e "${BLUE}💻 Local deployment completed${NC}"
        ;;
    "staging")
        echo -e "${YELLOW}🧪 Staging deployment completed${NC}"
        echo "Remember to run tests: docker-compose exec web python manage.py test"
        ;;
    "production")
        echo -e "${GREEN}🏭 Production deployment completed${NC}"
        echo "⚠️  Remember to:"
        echo "   - Configure SSL certificates"
        echo "   - Setup monitoring"
        echo "   - Configure backups"
        echo "   - Review security settings"
        ;;
esac