# Microservices Architecture

The AI Shopping Agent is split into independently owned services behind an API gateway.

## API Gateway

Provides the external entry point, routes requests to the appropriate service, and will contain cross-cutting gateway concerns later.

## Chatbot Service

Handles conversational shopping interactions, chat request models, and chatbot orchestration.

## Speech Service

Owns speech-related capabilities such as audio handling and speech-to-text or text-to-speech integration boundaries.

## Image Service

Handles image-related shopping capabilities and image processing integration boundaries.

## Retrieval Service

Is responsible for finding and retrieving relevant catalog or knowledge data from existing project resources.

## Recommendation Service

Produces personalized shopping recommendations based on retrieved product and user context.
