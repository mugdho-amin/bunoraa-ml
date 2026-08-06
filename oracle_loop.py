import time
import oci

# Configuration variables
COMPARTMENT_ID = "ocid1.tenancy.oc1..aaaaaaaallv4qaq3v6kxjrt25bvztb2e5hynhkcmh43a4zwmra7l5yjrveka"
SUBNET_ID = "ocid1.subnet.oc1.iad.aaaaaaaacwlof4kfr6szamxf2lrp47klytvdqex2scgs7khprye7dehtxkfa"
VCN_ID = "ocid1.vcn.oc1.iad.amaaaaaazpay7diat3pg5yi6ylibnojco3cbtscow6a6vuvsfjmrycy4z3iq"

IMAGE_ID = "ocid1.image.oc1.iad.aaaaaaaa3dvtpqhqrxddfkyk25jjropedhalubzmritlr2777zqj2ybtxa4a"
AVAILABILITY_DOMAIN = "US-ASHBURN-AD-3"
SHAPE = "VM.Standard.A1.Flex"
BOOT_VOLUME_SIZE_IN_GBS = 200

config = oci.config.from_file()
compute_client = oci.core.ComputeClient(config)


def create_instance() -> bool:
    """Provisions an OCI compute instance with standard API parameters."""
    launch_details = oci.core.models.LaunchInstanceDetails(
        compartment_id=COMPARTMENT_ID,
        availability_domain=AVAILABILITY_DOMAIN,
        shape=SHAPE,
        display_name="Bunoraa-ML",
        shape_config=oci.core.models.LaunchInstanceShapeConfigDetails(
            ocpus=4, memory_in_gbs=24
        ),
        source_details=oci.core.models.InstanceSourceViaImageDetails(
            source_type="image",
            image_id=IMAGE_ID,
            boot_volume_size_in_gbs=BOOT_VOLUME_SIZE_IN_GBS,
        ),
        create_vnic_details=oci.core.models.CreateVnicDetails(
            subnet_id=SUBNET_ID, assign_public_ip=True, display_name="Bunoraa-VNIC"
        ),
    )

    try:
        response = compute_client.launch_instance(launch_details)
        print("======================================")
        print(f"SUCCESS! Instance created: {response.data.id}")
        print("======================================")
        return True
    except oci.exceptions.ServiceError as e:
        if "Out of host capacity" in e.message or "Out of capacity" in e.message:
            print("Capacity not available. Retrying in 60 seconds...")
        else:
            print("--- FULL OCI SERVICE ERROR ---")
            print(f"Error Code: {e.code}")
            print(f"Status Code: {e.status}")
            print(f"Message: {e.message}")
            print(f"Request ID: {e.request_id}")
            print("------------------------------")
        return False
    except Exception as e:
        print(f"Network or Connection error occurred: {str(e)}")
        print("Retrying in 60 seconds...")
        return False


if __name__ == "__main__":
    while True:
        print(f"Attempting to provision instance at {time.strftime('%c')}...")
        if create_instance():
            break
        time.sleep(60)