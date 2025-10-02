# Use an official Node runtime as a parent image
FROM node:18-alpine

# Set the working directory in the container
WORKDIR /app

# Copy package.json and package-lock.json
COPY package*.json ./

# Install dependencies
RUN npm install

# Copy the rest of the application's code
COPY . .

# Your app binds to port 3000 so you'll need to expose it
EXPOSE 3000

# The command to start the React development server
CMD ["npm", "start"]