import express from 'express';
import cors from 'cors';
import helmet from 'helmet';
import dotenv from 'dotenv';
import spacesRoutes from './routes/spaces.js';
import assetsRoutes from './routes/assets.js';
import workOrdersRoutes from './routes/workOrders.js';
import bookingsRoutes from './routes/bookings.js';
import invoicesRoutes from './routes/invoices.js';
import logger from '../../config/logger.js';

dotenv.config();

const app = express();
const PORT = process.env.FACILITY_SERVICE_PORT || 3002;

// Middleware
app.use(helmet());
app.use(cors());
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true }));

// Health check
app.get('/health', (req, res) => {
  res.json({ status: 'ok', service: 'facility', timestamp: new Date().toISOString() });
});

// Routes
app.use('/spaces', spacesRoutes);
app.use('/assets', assetsRoutes);
app.use('/work-orders', workOrdersRoutes);
app.use('/bookings', bookingsRoutes);
app.use('/invoices', invoicesRoutes);

// Error handling
app.use((error, req, res, next) => {
  logger.error('Facility service error:', error);
  res.status(500).json({ error: 'Internal server error' });
});

app.listen(PORT, () => {
  logger.info(`Facility service running on port ${PORT}`);
});