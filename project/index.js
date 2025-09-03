import express from 'express';
import cors from 'cors';
import helmet from 'helmet';
import dotenv from 'dotenv';
import swaggerUi from 'swagger-ui-express';
import swaggerJsdoc from 'swagger-jsdoc';
import logger from './config/logger.js';

dotenv.config();

const app = express();
const PORT = process.env.PORT || 3000;

// Swagger configuration
const swaggerOptions = {
  definition: {
    openapi: '3.0.0',
    info: {
      title: 'Property Management API',
      version: '1.0.0',
      description: 'Multi-tenant Property + Facility + Hotel Management Backend'
    },
    servers: [
      {
        url: `http://localhost:${PORT}`,
        description: 'Development server'
      }
    ],
    components: {
      securitySchemes: {
        bearerAuth: {
          type: 'http',
          scheme: 'bearer',
          bearerFormat: 'JWT'
        }
      }
    }
  },
  apis: ['./services/*/routes/*.js', './services/*/server.js']
};

const specs = swaggerJsdoc(swaggerOptions);

// Middleware
app.use(helmet());
app.use(cors());
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true }));

// API Documentation
app.use('/docs', swaggerUi.serve, swaggerUi.setup(specs));

// Health check
app.get('/health', (req, res) => {
  res.json({ 
    status: 'ok', 
    timestamp: new Date().toISOString(),
    services: {
      auth: `http://localhost:${process.env.AUTH_SERVICE_PORT || 3001}`,
      facility: `http://localhost:${process.env.FACILITY_SERVICE_PORT || 3002}`
    }
  });
});

// Gateway routes - proxy to microservices
app.use('/api/auth', (req, res) => {
  res.json({ 
    message: 'Use Auth service directly', 
    endpoint: `http://localhost:${process.env.AUTH_SERVICE_PORT || 3001}${req.originalUrl.replace('/api/auth', '/auth')}`
  });
});

app.use('/api/facility', (req, res) => {
  res.json({ 
    message: 'Use Facility service directly', 
    endpoint: `http://localhost:${process.env.FACILITY_SERVICE_PORT || 3002}${req.originalUrl.replace('/api/facility', '')}`
  });
});

// Error handling
app.use((error, req, res, next) => {
  logger.error('Gateway error:', error);
  res.status(500).json({ error: 'Internal server error' });
});

app.listen(PORT, () => {
  logger.info(`API Gateway running on port ${PORT}`);
  logger.info(`API Documentation available at http://localhost:${PORT}/docs`);
});