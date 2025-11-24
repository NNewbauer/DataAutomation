import logging

def setup_logging():

    print("Setting up logging configuration...")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[logging.StreamHandler()]
    )
    logger = logging.getLogger("ordersync")
    return logger   
